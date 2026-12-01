# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 6 — Independent evaluation quality gate
# MAGIC
# MAGIC Reloads the newest registered model, evaluates it against the same held-
# MAGIC out governed features, and records an auditable pass/fail decision on
# MAGIC both the MLflow run and registered model version.

# COMMAND ----------

import os

import mlflow
from mlflow.tracking import MlflowClient
from mlops_workshop.data import prepare_dataset
from mlops_workshop.evaluate import evaluate_model, quality_gate
from mlops_workshop.feature_store import FeatureTableNames, join_feature_labels
from mlops_workshop.mlflow_utils import configure_exclusive_azureml_tracking

tracking_uri = configure_exclusive_azureml_tracking()
client = MlflowClient(tracking_uri=tracking_uri, registry_uri=tracking_uri)

model_name = os.environ.get("MODEL_NAME", "mlops-workshop-classifier")
dataset_source = os.environ.get("DATASET_SOURCE", "breast_cancer")
catalog = os.environ.get("WORKSHOP_CATALOG", "main")
schema = os.environ.get("WORKSHOP_SCHEMA", "mlops_workshop_dev")
tables = FeatureTableNames.from_catalog_schema(catalog, schema)
template_split = prepare_dataset(source=dataset_source, test_size=0.2, random_state=42)

thresholds = {
    "accuracy": float(os.environ.get("QUALITY_GATE_MIN_ACCURACY", 0.90)),
    "f1": float(os.environ.get("QUALITY_GATE_MIN_F1", 0.90)),
    "roc_auc": float(os.environ.get("QUALITY_GATE_MIN_ROC_AUC", 0.95)),
}

latest_versions = client.search_model_versions(f"name='{model_name}'")
if not latest_versions:
    raise RuntimeError(f"No registered versions found for model '{model_name}'.")
latest_version = max(latest_versions, key=lambda version: int(version.version))

try:
    spark  # noqa: F821
except NameError:
    spark = None

if spark is not None and spark.catalog.tableExists(tables.feature_table):
    feature_pdf = spark.table(tables.feature_table).toPandas()
    labels_pdf = spark.table(tables.labels_table).toPandas()
    x_test, y_test = join_feature_labels(
        feature_pdf, labels_pdf, "test", template_split.feature_names
    )
else:
    x_test, y_test = template_split.x_test, template_split.y_test

model_uri = f"models:/{model_name}/{latest_version.version}"
pipeline = mlflow.sklearn.load_model(model_uri)
metrics = evaluate_model(pipeline, x_test, y_test)
gate_result = quality_gate(metrics, thresholds=thresholds)
decision = "passed" if gate_result.passed else "failed"

client.set_tag(latest_version.run_id, "quality_gate", decision)
client.set_tag(latest_version.run_id, "quality_gate.summary", gate_result.summary())
client.set_model_version_tag(model_name, latest_version.version, "quality_gate", decision)
client.set_model_version_tag(model_name, latest_version.version, "promotion.target", "azureml-online")

print(f"{model_name} v{latest_version.version}: {gate_result.summary()}")
print(f"Metrics: {metrics}")
if not gate_result.passed:
    raise RuntimeError(gate_result.summary())
