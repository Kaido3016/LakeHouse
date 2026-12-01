# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 5 — Train, track, and register
# MAGIC
# MAGIC Reads the governed Unity Catalog feature table, joins labels by entity
# MAGIC key, trains a signed scikit-learn pipeline, logs all lineage evidence to
# MAGIC MLflow, and registers the resulting model in Azure Machine Learning.

# COMMAND ----------

import os

import mlflow
import sklearn
from mlflow.models import infer_signature
from mlops_workshop.data import prepare_dataset
from mlops_workshop.evaluate import evaluate_model
from mlops_workshop.feature_store import FeatureTableNames, join_feature_labels
from mlops_workshop.mlflow_utils import configure_exclusive_azureml_tracking, workshop_run
from mlops_workshop.train import DEFAULT_HYPERPARAMS, train_model

# COMMAND ----------

tracking_uri = configure_exclusive_azureml_tracking()
mlflow.set_experiment(os.environ.get("MLFLOW_EXPERIMENT_NAME", "mlops-workshop-dev"))

model_name = os.environ.get("MODEL_NAME", "mlops-workshop-classifier")
dataset_source = os.environ.get("DATASET_SOURCE", "breast_cancer")
try:
    orchestration_attempt = dbutils.widgets.get("orchestration_attempt")  # noqa: F821
except Exception:
    orchestration_attempt = os.environ.get("ORCHESTRATION_ATTEMPT", "manual")
catalog = os.environ.get("WORKSHOP_CATALOG", "main")
schema = os.environ.get("WORKSHOP_SCHEMA", "mlops_workshop_dev")
tables = FeatureTableNames.from_catalog_schema(catalog, schema)
template_split = prepare_dataset(source=dataset_source, test_size=0.2, random_state=42)

spark = globals().get("spark")

if spark is not None and spark.catalog.tableExists(tables.feature_table):
    feature_pdf = spark.table(tables.feature_table).toPandas()
    labels_pdf = spark.table(tables.labels_table).toPandas()
    x_train, y_train = join_feature_labels(
        feature_pdf, labels_pdf, "train", template_split.feature_names
    )
    x_test, y_test = join_feature_labels(
        feature_pdf, labels_pdf, "test", template_split.feature_names
    )
    lineage_mode = "unity_catalog_feature_store"
else:
    x_train, y_train = template_split.x_train, template_split.y_train
    x_test, y_test = template_split.x_test, template_split.y_test
    lineage_mode = "local_deterministic_fallback"

hyperparameters = {
    "n_estimators": int(os.environ.get("HP_N_ESTIMATORS", DEFAULT_HYPERPARAMS["n_estimators"])),
    "max_depth": int(os.environ.get("HP_MAX_DEPTH", DEFAULT_HYPERPARAMS["max_depth"])),
    "learning_rate": float(
        os.environ.get("HP_LEARNING_RATE", DEFAULT_HYPERPARAMS["learning_rate"])
    ),
}

# COMMAND ----------

with workshop_run("train-and-register") as run:
    trained = train_model(x_train, y_train, hyperparameters=hyperparameters)
    metrics = evaluate_model(trained.pipeline, x_test, y_test)

    mlflow.log_params(trained.hyperparameters)
    mlflow.log_params(
        {
            "dataset_source": dataset_source,
            "feature_table": tables.feature_table,
            "labels_table": tables.labels_table,
            "lineage_mode": lineage_mode,
            "train_rows": len(x_train),
            "test_rows": len(x_test),
        }
    )
    mlflow.log_metrics(metrics)
    mlflow.set_tags(
        {
            "training.platform": "azure-databricks",
            "registry.platform": "azure-machine-learning",
            "feature_store.platform": "databricks-unity-catalog",
            "databricks.orchestration_attempt": orchestration_attempt,
        }
    )

    mlflow.log_input(
        mlflow.data.from_pandas(
            x_train, name=f"governed-training-features-{orchestration_attempt}"
        ),
        "training",
    )
    mlflow.log_input(
        mlflow.data.from_pandas(x_test, name=f"held-out-features-{orchestration_attempt}"),
        "testing",
    )

    signature = infer_signature(x_train, trained.pipeline.predict(x_train))
    model_info = mlflow.sklearn.log_model(
        sk_model=trained.pipeline,
        artifact_path=f"attempts/{orchestration_attempt}/model",
        signature=signature,
        input_example=x_train.head(3),
        registered_model_name=model_name,
        pip_requirements=[
            f"scikit-learn=={sklearn.__version__}",
            "mlflow==2.21.3",
            "azureml-inference-server-http>=1.5,<2.0",
            "azureml-ai-monitoring>=1.0,<2.0",
        ],
    )

    print(f"Run ID: {run.info.run_id}")
    print(f"Registered model URI: {model_info.model_uri}")
    print(f"Metrics: {metrics}")
