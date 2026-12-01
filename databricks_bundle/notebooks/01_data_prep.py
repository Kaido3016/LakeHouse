# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 4 — Unity Catalog feature engineering
# MAGIC
# MAGIC Creates a genuine Databricks Feature Store table in Unity Catalog by
# MAGIC declaring an informational primary key in Databricks SQL. Any Unity
# MAGIC Catalog Delta table with a primary key is automatically a feature table.
# MAGIC Labels stay separate, making the join explicit and preventing leakage.

# COMMAND ----------

import os
import tempfile
from pathlib import Path

import mlflow
from mlops_workshop.data import prepare_dataset, summarize_numeric_columns
from mlops_workshop.feature_store import FeatureTableNames, build_feature_store_frames
from mlops_workshop.mlflow_utils import configure_exclusive_azureml_tracking, workshop_run

# COMMAND ----------

tracking_uri = configure_exclusive_azureml_tracking()
mlflow.set_experiment(os.environ.get("MLFLOW_EXPERIMENT_NAME", "mlops-workshop-dev"))

dataset_source = os.environ.get("DATASET_SOURCE", "breast_cancer")
try:
    orchestration_attempt = dbutils.widgets.get("orchestration_attempt")  # noqa: F821
except Exception:
    orchestration_attempt = os.environ.get("ORCHESTRATION_ATTEMPT", "manual")
catalog = os.environ.get("WORKSHOP_CATALOG", "main")
schema = os.environ.get("WORKSHOP_SCHEMA", "mlops_workshop_dev")
tables = FeatureTableNames.from_catalog_schema(catalog, schema)

split = prepare_dataset(source=dataset_source, test_size=0.2, random_state=42)
frames = build_feature_store_frames(split)
summary = summarize_numeric_columns(split.x_train, split.feature_names)

# COMMAND ----------

try:
    spark  # noqa: F821 - injected by Databricks
except NameError:
    spark = None

if spark is not None:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
    feature_sdf = spark.createDataFrame(frames.features)
    feature_columns_sql = ",\n".join(
        f"`{column}` DOUBLE NOT NULL" for column in frames.feature_names
    )
    spark.sql(
        f"""
        CREATE OR REPLACE TABLE {tables.feature_table} (
          `entity_id` BIGINT NOT NULL,
          `data_split` STRING NOT NULL,
          {feature_columns_sql},
          CONSTRAINT model_features_pk PRIMARY KEY (`entity_id`) RELY
        )
        USING DELTA
        COMMENT 'Governed offline features for the Azure Databricks and Azure ML MLOps demo'
        TBLPROPERTIES (
          'workshop.layer'='features',
          'workshop.domain'='mlops-demo',
          'workshop.pii'='none'
        )
        """
    )
    feature_sdf.write.mode("append").saveAsTable(tables.feature_table)

    spark.createDataFrame(frames.labels).write.mode("overwrite").option(
        "overwriteSchema", "true"
    ).saveAsTable(tables.labels_table)
    spark.sql(
        f"ALTER TABLE {tables.labels_table} SET TBLPROPERTIES "
        "('workshop.layer'='labels', 'workshop.pii'='none')"
    )
    primary_key = spark.sql(
        f"""
        SELECT constraint_name, constraint_type
        FROM {catalog}.information_schema.table_constraints
        WHERE table_schema = '{schema}'
          AND table_name = 'model_features'
          AND constraint_type = 'PRIMARY KEY'
        """
    ).collect()
    if not primary_key:
        raise RuntimeError(f"Primary key was not recorded for {tables.feature_table}.")
    print(f"Feature table: {tables.feature_table}; constraints={primary_key}")
    print(f"Labels table: {tables.labels_table}")
else:
    print("Local dry-run: Spark is unavailable; skipping Unity Catalog writes.")

# COMMAND ----------

with workshop_run("feature-engineering") as run:
    mlflow.log_params(
        {
            "dataset_source": dataset_source,
            "feature_table": tables.feature_table,
            "labels_table": tables.labels_table,
            "primary_key": "entity_id",
            "feature_count": len(frames.feature_names),
            "row_count": len(frames.features),
        }
    )
    mlflow.set_tags(
        {
            "databricks.feature_store": "unity_catalog",
            "databricks.feature_table": tables.feature_table,
            "data.classification": "public-demo",
            "databricks.orchestration_attempt": orchestration_attempt,
        }
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        baseline_path = Path(temp_dir) / "training_baseline.csv"
        summary.to_csv(baseline_path, index=False)
        mlflow.log_artifact(
            str(baseline_path),
            artifact_path=f"attempts/{orchestration_attempt}/feature_store",
        )
    print(f"Logged feature engineering evidence to run {run.info.run_id}")
