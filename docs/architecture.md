# Architecture

## Decision summary

This reference architecture uses each platform where it is strongest:

| Capability | System of record | Why |
|---|---|---|
| Data preparation and EDA | Azure Databricks | Spark, notebooks, Lakeflow Jobs, and Delta-native execution |
| Offline features | Databricks Feature Store in Unity Catalog | Primary-keyed feature tables, governance, discoverability, and lineage |
| Experiment tracking | Azure ML MLflow tracking server | One cross-compute experiment history and direct path to Azure ML release assets |
| Release model registry | Azure ML workspace registry | Single source for versions deployed to Azure ML endpoints |
| Batch inference | Azure Databricks | Distributed Spark UDF using the same MLflow package |
| Real-time inference | Azure ML managed online endpoint | Managed HTTPS serving, traffic routing, identity, telemetry, and autoscale path |
| Delivery automation | GitHub Actions + Databricks bundle + Bicep | Reviewable, repeatable, environment-aware changes |

## Logical flow

```mermaid
sequenceDiagram
    participant GH as GitHub Actions
    participant DBX as Databricks Lakeflow Job
    participant UC as Unity Catalog Feature Store
    participant MF as Azure ML MLflow
    participant REG as Azure ML Registry
    participant EP as Managed Online Endpoint

    GH->>DBX: Validate and deploy bundle
    DBX->>MF: Log EDA metrics and artifacts
    DBX->>UC: Create primary-keyed feature table + labels
    UC-->>DBX: Governed training/test features
    DBX->>MF: Log params, datasets, metrics, signature, model
    MF->>REG: Create versioned MLflow model asset
    DBX->>REG: Reload model and record quality gate
    DBX->>UC: Batch predictions with MLflow Spark UDF
    GH->>REG: Select newest quality_gate=passed version
    GH->>EP: Blue/green managed deployment
    GH->>EP: Contract smoke test
```

## Why exclusive Azure ML MLflow tracking

Microsoft supports both dual tracking and exclusive Azure ML tracking from Azure
Databricks. The decisive constraint is registry behavior: tracking can be dual,
but a single MLflow registration operation cannot register simultaneously in the
Databricks and Azure ML registries. Microsoft recommends exclusive Azure ML
tracking when Azure ML is the desired registry because it removes ambiguity and
simplifies deployment.

This project therefore sets both `mlflow.set_tracking_uri(...)` and
`mlflow.set_registry_uri(...)` to the Azure ML workspace URI before any run.
Databricks remains the training platform; Azure ML becomes the MLflow metadata,
artifact, release-registry, and serving plane.

A second reason is network portability. Microsoft's integration documentation
states that dual tracking is not supported when the Azure ML workspace uses
Private Link. Exclusive tracking remains the documented pattern, provided the
Databricks network can reach the private endpoint.

Official source: [Track Azure Databricks experiments with MLflow and Azure ML](https://learn.microsoft.com/azure/machine-learning/how-to-use-mlflow-azure-databricks?view=azureml-api-2).

## Feature-store design

`model_features` is a managed Unity Catalog Delta table with `entity_id`
declared as a `PRIMARY KEY ... RELY` constraint. Databricks automatically
recognizes UC Delta tables with primary keys as feature tables. `model_labels`
is separate, and training joins it one-to-one to features. The separation is
small but important: target values are not accidentally served or reused as
features.

The workshop uses the governed **offline** feature table for training and batch
inference. Real-time requests carry all 30 numeric inputs so the Azure ML
endpoint has no cross-service runtime dependency. For a client case requiring
latest-value lookup by entity ID, extend the design with Databricks Online
Feature Store / a Feature Serving endpoint and an explicit custom Azure ML
scoring adapter. That introduces latency, availability, identity, and network
dependencies and should not be implied by a toy demo.

Official sources: [Databricks Feature Store](https://learn.microsoft.com/azure/databricks/machine-learning/feature-store/) and [train with feature tables](https://learn.microsoft.com/azure/databricks/machine-learning/feature-store/train-models-with-feature-store).

## Model lifecycle and quality policy

The training task logs a model signature, input example, deterministic
hyperparameters, five evaluation metrics, dataset inputs, feature-table
coordinates, and a reproducible pip environment. Registration creates an Azure
ML model version. A separate task reloads that version and applies policy:

- accuracy ≥ 0.90
- F1 ≥ 0.90
- ROC AUC ≥ 0.95

Both the source run and model version receive `quality_gate=passed|failed`.
Release code refuses to select an untagged or failed version. This keeps the
deployment decision explicit, testable, and visible in the registry.

## Identity boundaries

```mermaid
flowchart TB
    DEV["Human facilitator"] -->|Azure CLI / Databricks U2M| CONTROL["Development control plane"]
    GHA["GitHub OIDC identity"] -->|Azure RBAC| ARM["Azure Resource Manager"]
    DBSP["Databricks OAuth service principal"] -->|Bundle deploy/run| DBX["Databricks workspace"]
    JOB["Databricks job identity"] -->|AzureML Data Scientist| AML["Azure ML MLflow + registry"]
    CLIENT["Endpoint consumer"] -->|Entra token + invoke RBAC| EP["Managed online endpoint"]
```

The short-lived delegated token path exists only for workshop tenants where app
registration is blocked. It stores an expiring token in Databricks Secrets and
resumes a seed MLflow run. Production uses a workload identity or service
principal, least-privilege Azure RBAC, OAuth M2M for Databricks, and Key Vault or
secret-scope references—never literal secrets in YAML.

## Serving and operations

Azure ML serves the standard MLflow PyFunc flavor. The request contract is
`input_data` with pandas split orientation (`columns` plus `data`). The endpoint
configuration defaults to Entra authentication and the deployment script supports
blue/green names and explicit traffic changes. Input/output data collection and
Application Insights provide the operational evidence; the PSI script is a
portable drift demonstration, not a substitute for a production monitoring SLO.

Official source: [Deploy MLflow models to online endpoints](https://learn.microsoft.com/azure/machine-learning/how-to-deploy-mlflow-models-online-endpoints?view=azureml-api-2).

## Deliberate boundaries

- The built-in dataset contains no client data and proves workflow, not domain value.
- The workshop is single-region and uses one small CPU instance.
- Public networking is a demo default; private-network production controls are documented in `infra/README.md`.
- Unity Catalog metastore assignment is account-level and validated after ARM deployment.
- Cross-workspace promotion should use an Azure ML Registry and separate dev/test/prod workspaces.
- An online feature store is an optional production extension, not silently simulated.
