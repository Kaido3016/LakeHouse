# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 3 — Exploratory data analysis
# MAGIC
# MAGIC Produces a compact, reviewable EDA package: data-quality metrics, class
# MAGIC balance, strongest target correlations, distributions, and a correlation
# MAGIC heatmap. Every table and image is logged to the Azure ML MLflow run so
# MAGIC the evidence survives beyond the notebook session.

# COMMAND ----------

import os
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import mlflow
import pandas as pd
import seaborn as sns
from mlops_workshop.data import prepare_dataset
from mlops_workshop.eda import class_balance, data_quality_summary, strongest_correlations
from mlops_workshop.mlflow_utils import configure_exclusive_azureml_tracking, workshop_run

# COMMAND ----------

tracking_uri = configure_exclusive_azureml_tracking()
experiment_name = os.environ.get("MLFLOW_EXPERIMENT_NAME", "mlops-workshop-dev")
mlflow.set_experiment(experiment_name)

dataset_source = os.environ.get("DATASET_SOURCE", "breast_cancer")
try:
    orchestration_attempt = dbutils.widgets.get("orchestration_attempt")  # noqa: F821
except Exception:
    orchestration_attempt = os.environ.get("ORCHESTRATION_ATTEMPT", "manual")
split = prepare_dataset(source=dataset_source, test_size=0.2, random_state=42)
frame = pd.concat(
    [
        pd.concat([split.x_train, split.y_train.rename("target")], axis=1),
        pd.concat([split.x_test, split.y_test.rename("target")], axis=1),
    ],
    ignore_index=True,
)

quality = data_quality_summary(frame)
balance = class_balance(frame["target"])
correlations = strongest_correlations(frame, target_column="target", limit=10)
top_features = correlations["feature"].head(8).tolist()

print(f"Dataset: {dataset_source}; shape={frame.shape}; tracking={tracking_uri}")
display(balance)  # noqa: F821 - provided by Databricks
display(correlations)  # noqa: F821 - provided by Databricks

# COMMAND ----------

with workshop_run("eda") as run:
    mlflow.log_param("dataset_source", dataset_source)
    mlflow.log_param("feature_count", len(split.feature_names))
    mlflow.set_tag("databricks.orchestration_attempt", orchestration_attempt)
    mlflow.log_metrics({f"data_quality.{key}": float(value) for key, value in quality.items()})

    with tempfile.TemporaryDirectory() as temp_dir:
        output = Path(temp_dir)
        frame.describe(include="all").T.to_csv(output / "descriptive_statistics.csv")
        balance.to_csv(output / "class_balance.csv", index=False)
        correlations.to_csv(output / "target_correlations.csv", index=False)

        sns.set_theme(style="whitegrid", context="talk")
        fig, ax = plt.subplots(figsize=(7, 4))
        sns.barplot(data=balance, x="class", y="proportion", hue="class", legend=False, ax=ax)
        ax.set(title="Class balance", xlabel="Target class", ylabel="Proportion")
        fig.tight_layout()
        fig.savefig(output / "class_balance.png", dpi=160)
        plt.close(fig)

        fig, axes = plt.subplots(2, 2, figsize=(12, 8))
        for feature, ax in zip(top_features[:4], axes.flat, strict=False):
            sns.histplot(data=frame, x=feature, hue="target", kde=True, ax=ax, element="step")
            ax.set_title(feature.replace("_", " ").title())
        fig.suptitle("Top feature distributions by class", y=1.02)
        fig.tight_layout()
        fig.savefig(output / "feature_distributions.png", dpi=160, bbox_inches="tight")
        plt.close(fig)

        heatmap_columns = [*top_features, "target"]
        fig, ax = plt.subplots(figsize=(10, 8))
        sns.heatmap(frame[heatmap_columns].corr(), cmap="vlag", center=0, ax=ax)
        ax.set_title("Correlation structure — strongest target relationships")
        fig.tight_layout()
        fig.savefig(output / "correlation_heatmap.png", dpi=160)
        plt.close(fig)

        mlflow.log_artifacts(
            str(output), artifact_path=f"attempts/{orchestration_attempt}/eda"
        )
    print(f"Logged EDA evidence to run {run.info.run_id}")
