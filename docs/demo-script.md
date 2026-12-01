# 15-minute client demo script

The strongest demo tells one story: **a governed feature becomes a tested model,
and only a tested model becomes a live endpoint.** Keep portals open in separate
tabs before the session.

## 0:00–1:30 — Outcome and division of responsibility

Open the root README and architecture diagram.

> Databricks is our governed data and training plane. MLflow is the portable
> lifecycle contract. Azure ML is our controlled release and real-time serving
> plane. The model is intentionally simple so every minute is about MLOps.

Point out the live-evidence table. Do not begin with infrastructure menus.

## 1:30–4:00 — EDA and feature governance

Open Databricks Jobs, select the successful pipeline, then open the EDA task.
Show class balance, the feature distribution artifact, and the correlation
heatmap. Move to Catalog Explorer and open `model_features`:

- `entity_id` is the primary key;
- the table is visible as a feature table in Unity Catalog;
- labels are held separately in `model_labels`;
- the source is deterministic and contains no client data.

Key line: **the notebook is exploratory; the tables and artifacts are durable.**

## 4:00–7:00 — Reproducible MLflow run

Open Azure ML Studio → Jobs / Experiments → `mlops-workshop-dev`. Select the
training run and show:

- Databricks as the training platform tag;
- feature table and labels coordinates;
- deterministic hyperparameters;
- accuracy, precision, recall, F1, and ROC AUC;
- dataset inputs, model signature, input example, and packaged environment.

Key line: **the training cluster can disappear; the experiment evidence cannot.**

## 7:00–9:00 — Quality gate and registry

Return to the Databricks pipeline graph. Show that evaluation is a separate task
after registration and that failure stops downstream batch scoring. In Azure ML
Models, open the version tags and show `quality_gate=passed`.

Explain that release code queries the tag; it does not blindly deploy `latest`.

## 9:00–12:00 — Two inference modes, one MLflow model

In Catalog Explorer, show `batch_predictions` written by Databricks using an
MLflow Spark UDF. Then move to Azure ML Endpoints:

- model version and deployment name;
- model version 3 on deployment `green`;
- 100% traffic to green;
- Microsoft Entra token authentication;
- request/response data collection and Application Insights.

Run the smoke command or use the Studio Test tab with `samples/endpoint-request.json`.
The single row returns one prediction.

Key line: **one portable model package supports distributed batch and managed online serving.**

## 12:00–14:00 — CI/CD and rollback

Open `.github/workflows/ci.yml` and `deploy.yml`. Show:

- Python matrix, lint, coverage, Bicep compile, and secret scan;
- GitHub OIDC for Azure;
- bundle validation/deploy/run;
- quality-aware endpoint deployment;
- blue/green traffic and the rollback runbook.

Avoid implying the workflow is production-complete without networking, policy,
and environment separation. Those gates are documented in `infra/README.md`.

## 14:00–15:00 — Close

End on the client architecture brief, not a terminal.

> The value is not this classifier. The value is that data lineage, experiment
> evidence, release policy, and serving operations form one repeatable path.

## Pre-demo checklist

- Run `make verify`.
- Confirm the latest Databricks run is green and clusters are terminated.
- Invoke the Azure ML endpoint once with the checked sample.
- Open the feature table, MLflow run, model version, endpoint, and workflow tabs.
- Confirm no secret or key is visible in terminal history or screen sharing.
- Keep the self-contained HTML brief open as the fallback if portal access is slow.
