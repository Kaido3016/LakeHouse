# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 7 — Databricks batch inference
# MAGIC
# MAGIC Loads the Azure ML registered MLflow model back into Databricks as a
# MAGIC Spark UDF and writes predictions to a governed Delta table. This proves
# MAGIC that the same portable MLflow model supports both Azure ML real-time
# MAGIC serving and Databricks batch processing.

# COMMAND ----------

import os

import mlflow
from mlflow.tracking import MlflowClient
from mlops_workshop.data import prepare_dataset
from mlops_workshop.feature_store import FeatureTableNames
from mlops_workshop.mlflow_utils import configure_exclusive_azureml_tracking, workshop_run
from pyspark.sql import functions as F

tracking_uri = configure_exclusive_azureml_tracking()
mlflow.set_experiment(os.environ.get("MLFLOW_EXPERIMENT_NAME", "mlops-workshop-dev"))
client = MlflowClient(tracking_uri=tracking_uri, registry_uri=tracking_uri)

model_name = os.environ.get("MODEL_NAME", "mlops-workshop-classifier")
dataset_source = os.environ.get("DATASET_SOURCE", "breast_cancer")
try:
    orchestration_attempt = dbutils.widgets.get("orchestration_attempt")  # noqa: F821
except Exception:
    orchestration_attempt = os.environ.get("ORCHESTRATION_ATTEMPT", "manual")
attempt_key = orchestration_attempt.replace("-", "_")
catalog = os.environ.get("WORKSHOP_CATALOG", "main")
schema = os.environ.get("WORKSHOP_SCHEMA", "mlops_workshop_dev")
tables = FeatureTableNames.from_catalog_schema(catalog, schema)
feature_names = prepare_dataset(source=dataset_source).feature_names

passed_versions = [
    version
    for version in client.search_model_versions(f"name='{model_name}'")
    if version.tags.get("quality_gate") == "passed"
]
if not passed_versions:
    raise RuntimeError(f"No quality-gate-passed version exists for {model_name}.")
selected = max(passed_versions, key=lambda version: int(version.version))
model_uri = f"models:/{model_name}/{selected.version}"

features = spark.table(tables.feature_table).filter(F.col("data_split") == "test")  # noqa: F821
labels = spark.table(tables.labels_table).select("entity_id", "target")  # noqa: F821
predict = mlflow.pyfunc.spark_udf(spark, model_uri=model_uri, result_type="long")  # noqa: F821
scored = (
    features.withColumn("prediction", predict(*[F.col(name) for name in feature_names]))
    .join(labels, on="entity_id", how="left")
    .withColumn("model_name", F.lit(model_name))
    .withColumn("model_version", F.lit(str(selected.version)))
    .withColumn("scored_at", F.current_timestamp())
)
scored.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(
    tables.predictions_table
)

accuracy = scored.select(F.avg((F.col("prediction") == F.col("target")).cast("double"))).first()[0]
with workshop_run("batch-score") as run:
    mlflow.log_params(
        {
            f"batch.{attempt_key}.model_name": model_name,
            f"batch.{attempt_key}.model_version": selected.version,
            f"batch.{attempt_key}.source_feature_table": tables.feature_table,
            f"batch.{attempt_key}.predictions_table": tables.predictions_table,
        }
    )
    mlflow.set_tags(
        {
            "batch.latest.model_name": model_name,
            "batch.latest.model_version": selected.version,
            "batch.latest.predictions_table": tables.predictions_table,
        }
    )
    mlflow.log_metric("batch_accuracy", float(accuracy))
    mlflow.log_metric("batch_rows", float(scored.count()))
    print(f"Wrote {tables.predictions_table}; accuracy={accuracy:.4f}; run={run.info.run_id}")
