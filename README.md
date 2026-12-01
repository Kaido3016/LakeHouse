<div align="center">
  <p>
    <img src="docs/assets/azure-databricks.svg" alt="Azure Databricks" width="72" />
    &nbsp;&nbsp;&nbsp;&nbsp;
    <img src="docs/assets/azure-machine-learning.svg" alt="Azure Machine Learning" width="72" />
  </p>
  <h1>Lakehouse to Live Endpoint</h1>
  <p><strong>A client-ready Azure Databricks × Azure Machine Learning MLOps reference implementation</strong></p>
  <p>Unity Catalog feature engineering · MLflow lifecycle · governed quality gates · Azure ML managed serving · GitHub Actions</p>
  <p>
    <img alt="Python 3.10-3.12" src="https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?logo=python&logoColor=white" />
    <img alt="MLflow 2.21.3" src="https://img.shields.io/badge/MLflow-2.21.3-0194E2?logo=mlflow&logoColor=white" />
    <img alt="Databricks Runtime 16.4 LTS ML" src="https://img.shields.io/badge/Databricks-16.4_LTS_ML-FF3621?logo=databricks&logoColor=white" />
    <img alt="Azure ML CLI v2" src="https://img.shields.io/badge/Azure_ML-CLI_v2-0078D4?logo=microsoftazure&logoColor=white" />
    <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-222222" />
  </p>
</div>

---

This project demonstrates a deliberate division of responsibility:

- **Azure Databricks** performs governed data preparation, EDA, Unity Catalog feature engineering, scalable training, and batch scoring.
- **MLflow** provides the portable experiment, metric, artifact, signature, and model packaging contract.
- **Azure Machine Learning** is the single release registry and owns secure real-time deployment, traffic routing, data collection, and endpoint operations.
- **GitHub Actions** validates code and infrastructure on every change and promotes only models that pass the explicit quality gate.

The implementation uses scikit-learn's built-in breast-cancer dataset because it is deterministic, realistic enough for a binary-classification walkthrough, and needs no data download. **It is demonstration data only; the endpoint must not be used for clinical decisions.**

## Live deployment evidence

The checked environment was verified on **6 August 2026** in Azure subscription `sub-globster-gw-stg`:

| Layer | Verified resource | State |
|---|---|---|
| Databricks workspace | `dbw-rzmlops804-7fubxe35du7ns` (`eastus2`, Premium, Unity Catalog enabled) | Succeeded |
| Lakeflow Job | `[dev roeyzalta] [dev] mlops-workshop-training-pipeline` | Run `460703609150420` succeeded |
| Unity Catalog | `dbw_rzmlops804_7fubxe35du7ns.mlops_workshop_dev` | 569 feature rows; 114 batch predictions |
| Azure ML workspace | `aml-rzmlops804-7fubxe35du7ns` | Succeeded |
| Registered model | `mlops-workshop-classifier:3` | Quality gate passed |
| Managed endpoint | `mlops-workshop-endpoint` / deployment `green` | Succeeded, Entra auth, 100% traffic; smoke passed |

See [deployment evidence](docs/deployment-evidence.md) for resource IDs, run links, security posture, and the repeatable verification commands. No credentials or endpoint keys are committed.

## Architecture at a glance

```mermaid
flowchart LR
    GH["GitHub Actions<br/>OIDC + quality checks"]
    DBX["Azure Databricks<br/>Lakeflow Jobs"]
    UC["Unity Catalog<br/>Delta feature tables"]
    MF["MLflow tracking<br/>Azure ML workspace"]
    REG["Azure ML model registry<br/>version + quality tags"]
    EP["Azure ML managed endpoint<br/>AAD auth + blue/green"]
    MON["Azure Monitor<br/>inputs, outputs, latency"]

    GH -->|deploy bundle| DBX
    DBX -->|create / read| UC
    UC -->|governed training set| DBX
    DBX -->|metrics, artifacts, signed MLflow model| MF
    MF -->|register after training| REG
    GH -->|deploy only if gate = passed| EP
    REG --> EP
    EP --> MON
```

Why a single Azure ML registry? Microsoft documents that MLflow tracking can target both platforms, but model registries cannot register to Azure Databricks and Azure ML simultaneously. Pointing tracking and registration exclusively at Azure ML removes promotion ambiguity and provides the shortest supported route to a managed endpoint, while Unity Catalog remains the governed feature system. The rationale and alternatives are in [architecture.md](docs/architecture.md).

## End-to-end flow

1. `00_eda.py` profiles the dataset and logs class balance, distribution, correlation, and quality artifacts.
2. `01_data_prep.py` creates an offline Unity Catalog feature table with a primary key and a separate labels table.
3. `02_train_and_register.py` joins labels to governed features, trains a deterministic pipeline, logs metrics/signature/artifacts to Azure ML through MLflow, and registers a model version.
4. `03_evaluate_gate.py` independently reloads the model and fails the Lakeflow Job unless accuracy, F1, and ROC AUC meet policy.
5. `deploy_endpoint.py` selects only a `quality_gate=passed` version, deploys it with blue/green traffic control, and enables input/output collection.
6. `smoke_test.py` sends the checked-in split-orientation MLflow request and validates the response contract.
7. `check_drift.py` demonstrates explainable PSI-based drift detection while Azure ML supplies operational telemetry.

## Repository map

```text
.
├── .github/workflows/          CI validation and OIDC deployment workflows
├── azureml/                    Managed endpoint/deployment specifications
├── databricks_bundle/          Bundle, notebooks, and shared package
├── docs/                       Architecture, demo script, evidence, operations
├── infra/                      Subscription-scoped Bicep
├── monitoring/                 Monitoring and data-quality guidance
├── samples/                    Safe request/response examples
├── scripts/                    Deploy, invoke, drift, and verification tools
├── tests/                      Fast unit and contract tests
├── Makefile                    Consistent developer commands
└── pyproject.toml              Reproducible package and tool configuration
```

## Quick start

### 1. Local verification

```bash
make setup
make lint
make test
make validate-infra
```

### 2. Configure Azure and Databricks

```bash
cp .env.example .env
az login
databricks auth login --host "$DATABRICKS_HOST"
```

Use service-principal or workload-identity authentication for unattended jobs. The facilitator path for tenants that block app registration is isolated in [lab-guide.md](docs/lab-guide.md); it is not the production recommendation.

### 3. Deploy and run Databricks

```bash
cd databricks_bundle
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run mlops_workshop_pipeline -t dev
```

### 4. Deploy and test Azure ML serving

```bash
python scripts/deploy_endpoint.py \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --workspace "$AZUREML_WORKSPACE_NAME" \
  --model-name "$MODEL_NAME" \
  --endpoint "$AZUREML_ENDPOINT_NAME"

python scripts/smoke_test.py \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --workspace "$AZUREML_WORKSPACE_NAME" \
  --endpoint "$AZUREML_ENDPOINT_NAME" \
  --request samples/endpoint-request.json
```

## Client demo

Start with the self-contained [client architecture brief](docs/client-architecture.html), then follow the [15-minute demo script](docs/demo-script.md). The narrative moves from outcome to evidence: governed features → reproducible run → explicit quality gate → versioned registry → live endpoint → monitoring.

GitHub environment variables, OIDC subjects, release gates, and the exact
promotion behavior are documented in [GitHub Actions activation](docs/github-cicd.md).

## Security posture

- GitHub Actions authenticates to Azure with **OIDC federation**, not a stored Azure password.
- Production Databricks automation uses **OAuth machine-to-machine** authentication.
- Azure ML endpoint configuration uses **Microsoft Entra token authentication**; key auth is retained only as a workshop fallback.
- Secrets belong in Azure Key Vault / Databricks secret scopes and never in YAML, notebooks, samples, logs, or repository variables.
- The demo Bicep defaults favor accessibility. [Production hardening](infra/README.md#production-hardening) covers private networking, managed outbound, customer-managed keys, and policy controls.

## Official references

- [Track Azure Databricks experiments with MLflow and Azure ML](https://learn.microsoft.com/azure/machine-learning/how-to-use-mlflow-azure-databricks?view=azureml-api-2)
- [Configure Azure ML as an MLflow tracking server](https://learn.microsoft.com/azure/machine-learning/how-to-use-mlflow-configure-tracking?view=azureml-api-2)
- [Databricks Feature Store in Unity Catalog](https://learn.microsoft.com/azure/databricks/machine-learning/feature-store/)
- [Deploy MLflow models to Azure ML online endpoints](https://learn.microsoft.com/azure/machine-learning/how-to-deploy-mlflow-models-online-endpoints?view=azureml-api-2)
- [Official Azure architecture icons and usage terms](https://learn.microsoft.com/azure/architecture/icons/)

A dated decision log is available in [research.md](docs/research.md).

## License

Code is available under the [MIT License](LICENSE). Microsoft Azure product icons in `docs/assets/` retain Microsoft rights and are included only for architecture diagrams, training materials, and documentation under the [Azure Architecture Center icon terms](https://learn.microsoft.com/azure/architecture/icons/).
