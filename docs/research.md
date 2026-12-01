# Research and decision record

**Research date:** 6 August 2026. Only primary Microsoft and Databricks
documentation was used for shelf-life-sensitive architecture choices.

## Findings

### 1. Azure ML can be the remote MLflow server for Databricks

Azure ML workspaces expose an `azureml://` MLflow tracking URI. External
compute—including Azure Databricks—can set that URI and use the normal MLflow
API. The `azureml-mlflow` package supplies authentication and connectivity.

Source: [Configure MLflow for Azure ML](https://learn.microsoft.com/azure/machine-learning/how-to-use-mlflow-configure-tracking?view=azureml-api-2).

### 2. Tracking can be dual; registries cannot be simultaneous

The official Databricks integration guide states that dual tracking logs to both
workspaces, but registries must use either Databricks or Azure ML. When Azure ML
deployment is the target, the guide recommends Azure ML tracking/registry to
remove ambiguity. It also states that dual tracking is unsupported with an Azure
ML Private Link workspace.

Decision: exclusive Azure ML tracking and registry; Unity Catalog remains the
feature/governance system.

Source: [Track Databricks experiments with MLflow and Azure ML](https://learn.microsoft.com/azure/machine-learning/how-to-use-mlflow-azure-databricks?view=azureml-api-2).

### 3. Unity Catalog feature tables supersede the legacy workspace store

Databricks recommends Feature Engineering in Unity Catalog. Any Unity Catalog
Delta table with a primary key can act as a feature table; tables can be created
through Databricks SQL, the Python client, or Lakeflow pipelines.

Decision: create `model_features` in the user-owned schema with a Databricks SQL
`PRIMARY KEY ... RELY` constraint, keep labels separate, and do not use the
legacy Workspace Feature Store. This avoids broadening catalog permissions for
the Feature Engineering service API while retaining native feature discovery.

Sources: [Feature Store overview](https://learn.microsoft.com/azure/databricks/machine-learning/feature-store/), [Unity Catalog feature tables](https://learn.microsoft.com/azure/databricks/machine-learning/feature-store/uc/feature-tables-uc), and [constraint syntax](https://learn.microsoft.com/azure/databricks/sql/language-manual/sql-ref-syntax-ddl-create-table-constraint).

### 4. Azure ML directly serves MLflow PyFunc models

Azure ML managed online endpoints can deploy an MLflow model without a custom
score script when the model exposes the Python-function flavor. Microsoft
recommends Entra token authentication for production and recommends registering
the model separately before referencing it from the deployment.

Decision: signed PyFunc model, Azure ML model version as a release asset, AAD
endpoint auth, and a quality-tag-aware deployment script.

Sources: [Deploy MLflow models](https://learn.microsoft.com/azure/machine-learning/how-to-deploy-mlflow-models-online-endpoints?view=azureml-api-2) and [managed deployment schema](https://learn.microsoft.com/azure/machine-learning/reference-yaml-deployment-managed-online?view=azureml-api-2).

### 5. Runtime, MLflow, and Feature Engineering versions are one compatibility unit

Databricks publishes a runtime compatibility matrix. DBR 16.4 LTS ML includes
MLflow 2.21.3 and Feature Engineering 0.10.2; overriding only one member of that
pair can break internal Feature Engineering imports.

Decision: pin DBR 16.4 LTS ML and MLflow 2.21.3, use the runtime-bundled Feature
Engineering client, and avoid task-level replacement of either runtime library.

Source: [Databricks Runtime versions and compatibility](https://docs.databricks.com/aws/en/release-notes/runtime).

### 6. Production automation should use non-human identity

Databricks recommends OAuth machine-to-machine authentication for automation and
Azure ML documentation recommends service principals for unattended MLflow use.

Decision: GitHub OIDC for Azure resource deployment, Databricks OAuth M2M for the
workspace, and an Azure workload identity/service principal for the Databricks
job. The delegated-token helper is explicitly workshop-only.

Sources: [Databricks remote MLflow authentication](https://learn.microsoft.com/azure/databricks/mlflow/tracking-server-configuration) and the Azure ML tracking guide above.

### 7. Official Azure icons have restricted documentation terms

Microsoft permits the official icon package for architecture diagrams, training
materials, and documentation. Icons must not be distorted or used to represent
a non-Microsoft product.

Decision: copy the SVGs unmodified, label each product beside its icon, and record
provenance in `docs/assets/README.md`.

Source: [Azure Architecture Center icons](https://learn.microsoft.com/azure/architecture/icons/).
