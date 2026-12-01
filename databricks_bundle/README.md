# Databricks bundle — `mlops_workshop`

This bundle owns the Databricks side of the reference implementation: EDA,
Unity Catalog feature engineering, training, Azure ML-hosted MLflow tracking,
the independent quality gate, and batch scoring. Azure ML online deployment
is a separate release stage under `../scripts/`.

## Pipeline

```text
00 EDA
  ↓
01 Unity Catalog feature engineering
  ↓
02 train + Azure ML MLflow registration
  ↓
03 independent quality gate
  ↓
04 Databricks batch scoring with the registered MLflow model
```

## Layout

```text
databricks_bundle/
├── databricks.yml
├── requirements-cluster.txt
├── resources/ml_pipeline.job.yml
├── notebooks/
│   ├── 00_eda.py
│   ├── 01_data_prep.py
│   ├── 02_train_and_register.py
│   ├── 03_evaluate_gate.py
│   └── 04_batch_score.py
└── src/mlops_workshop/
```

## Authentication

The notebooks point MLflow tracking and registry explicitly at Azure ML.
Unattended jobs should use an Azure workload identity or service principal and
Databricks OAuth M2M. The bundle also accepts a short-lived Azure ML token and
seed run ID for constrained, facilitator-led workshops. That fallback is
documented in `../docs/lab-guide.md` and is not the production recommendation.

No secret value is committed. `MLFLOW_TRACKING_TOKEN` resolves from a
Databricks secret scope; Azure service-principal credentials should be injected
through secret references or a governed cluster policy.

## Commands

Pass the target-specific variables shown in the root lab guide:

```bash
databricks bundle validate -t dev --var "$BUNDLE_VARS"
databricks bundle deploy -t dev --var "$BUNDLE_VARS"
databricks bundle run mlops_workshop_pipeline -t dev --var "$BUNDLE_VARS"
```

The development target uses the current authenticated user. The production target
requires `prod_run_as`, the application ID of the Databricks service principal.

## Architecture notes

- MLflow tracking and registry are exclusive to Azure ML; no unused Databricks
  experiment or registered-model resource is declared.
- Databricks SQL creates `model_features` with `entity_id` as a
  `PRIMARY KEY ... RELY`; Unity Catalog recognizes it as a feature table.
  Labels are stored separately.
- Dedicated (`SINGLE_USER` API value) access mode is used for Unity Catalog.
- One ephemeral single-node ML runtime keeps demo cost and startup time visible.
- The quality gate is a separate task and release code selects only versions
  tagged `quality_gate=passed`.
- `batch_predictions` proves the Azure ML-registered PyFunc model can be reused
  from Databricks as a Spark UDF.
