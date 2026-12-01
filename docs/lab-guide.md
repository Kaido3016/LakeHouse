# Facilitator lab guide

## Prerequisites

- Azure CLI 2.38+ with the ML v2 extension
- Databricks CLI 0.218+
- Python 3.10–3.12
- Contributor on the workshop resource group
- Databricks workspace admin for the setup steps
- Unity Catalog-enabled Premium Databricks workspace

## 1. Local environment

```bash
make setup
cp .env.example .env
az login
az account set --subscription "$AZURE_SUBSCRIPTION_ID"
databricks auth login --host "$DATABRICKS_HOST"
```

Do not source `.env` in a shared terminal if it contains anything secret. The
example file deliberately contains only coordinates and policy values.

## 2. Provision or reconcile Azure

Review changes before applying:

```bash
az deployment sub what-if --location "$AZURE_LOCATION" \
  --template-file infra/main.bicep \
  --parameters infra/parameters/workshop.bicepparam
```

Apply only after the resource names and networking posture are correct. Unity
Catalog metastore assignment is account-level; verify `databricks catalogs list`
returns the intended catalog before running the bundle.

## 3. Configure MLflow authentication

### Production / unattended path

Create an Azure workload identity or service principal, grant the minimum Azure ML
permissions required to create experiments, models, and deployments, and expose
`AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, and `AZURE_CLIENT_SECRET` to the Databricks
job through secret-scope references or a governed cluster policy. Configure a
Databricks OAuth M2M principal for bundle deployment.

### Workshop-only delegated fallback

Use this only when tenant policy prevents creating an application identity:

```bash
TRACKING_URI=$(az ml workspace show -g "$AZURE_RESOURCE_GROUP" \
  -n "$AZUREML_WORKSPACE_NAME" --query mlflow_tracking_uri -o tsv)
python scripts/prepare_workshop_auth.py --tracking-uri "$TRACKING_URI"
```

The command prints a non-secret seed run ID and stores an expiring Azure ML token
in the configured Databricks secret scope. Pass the run ID as the bundle
`mlflow_run_id` variable. Refresh before each workshop; never call this a
production identity design.

## 4. Deploy the Databricks bundle

```bash
cd databricks_bundle
databricks bundle validate -t dev \
  --var="catalog_name=$DATABRICKS_CATALOG" \
  --var="azure_subscription_id=$AZURE_SUBSCRIPTION_ID" \
  --var="azure_tenant_id=$AZURE_TENANT_ID" \
  --var="azure_resource_group=$AZURE_RESOURCE_GROUP" \
  --var="azureml_workspace_name=$AZUREML_WORKSPACE_NAME" \
  --var="azureml_tracking_uri=$TRACKING_URI"

databricks bundle deploy -t dev  # repeat the same --var values
databricks bundle run mlops_workshop_pipeline -t dev  # repeat the same --var values
```

Expected graph: EDA → Feature Engineering → Train/Register → Quality Gate → Batch Score.

## 5. Deploy real-time serving

```bash
python scripts/deploy_endpoint.py \
  --subscription-id "$AZURE_SUBSCRIPTION_ID" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --workspace "$AZUREML_WORKSPACE_NAME" \
  --model-name "$MODEL_NAME" \
  --endpoint "$AZUREML_ENDPOINT_NAME"

python scripts/smoke_test.py \
  --subscription-id "$AZURE_SUBSCRIPTION_ID" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --workspace "$AZUREML_WORKSPACE_NAME" \
  --endpoint "$AZUREML_ENDPOINT_NAME" \
  --request samples/endpoint-request.json
```

## Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| MLflow 401/403 | Expired token or missing RBAC | Refresh workshop auth or inspect job identity role |
| Feature client error | No Unity Catalog / wrong access mode | Catalog assignment and Dedicated cluster mode |
| Bundle build misses package | Python version or wheel path | `python -m pip wheel .. --no-deps` from bundle root |
| Quality gate fails | Real metric regression | Compare metrics; do not bypass the gate for a production release |
| Endpoint deployment times out | SKU quota or image build | Deployment logs and regional quota |
| Endpoint returns schema error | Wrong JSON orientation/order | Use `samples/endpoint-request.json` exactly |

## Cost and cleanup

Job clusters terminate when the run ends. Managed online endpoints continue to
bill while a deployment has instances. For a temporary workshop, remove the
deployment or endpoint after the session. Do not delete a shared resource group
without confirming ownership and recovery requirements.
