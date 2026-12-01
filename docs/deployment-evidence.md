# Verified deployment evidence

- **Observed:** 6 August 2026
- **Subscription:** `sub-globster-gw-stg` (`f121f4ce-c0e3-48c3-a6ba-c9c933daf5e4`)
- **Region:** `eastus2`
- **Resource group:** `rg-mlops-workshop`

## Azure Databricks

- Workspace: `dbw-rzmlops804-7fubxe35du7ns`
- SKU: Premium
- Unity Catalog: enabled
- Workspace URL: `https://adb-7405609858083066.6.azuredatabricks.net`
- Catalog: `dbw_rzmlops804_7fubxe35du7ns`
- Schema: `mlops_workshop_dev`
- Job ID: `1124521524808265`
- Verified successful run: `460703609150420` (repair-resolved `TERMINATED / SUCCESS`)
- Run URL: <https://adb-7405609858083066.6.azuredatabricks.net/?o=7405609858083066#job/1124521524808265/run/460703609150420>
- Runtime: Databricks Runtime `16.4.x-cpu-ml-scala2.12`, Dedicated / single-node
- Feature table: `model_features`, 569 rows, 30 numeric features, non-null
  `entity_id` primary key, and `data_split`
- Labels table: `model_labels`
- Batch table: `batch_predictions`, Delta version 2, 114 rows, model v3

The successful run created the primary-keyed Unity Catalog feature table,
separate labels, Azure ML MLflow model v3, an independent passing quality gate,
and the Databricks batch-prediction table. The two older split tables remain as
clearly unused workshop history; the bundle reads only `model_features` and
`model_labels`.

## Azure Machine Learning

- Workspace: `aml-rzmlops804-7fubxe35du7ns`
- MLflow tracking URI: `azureml://eastus2.api.azureml.ms/mlflow/v1.0/.../workspaces/aml-rzmlops804-7fubxe35du7ns`
- Model: `mlops-workshop-classifier:3`
- Source MLflow run: `6530088b-9717-403c-b936-6f4a71539ffe`
- Artifact attempt: `460703609150420-2`
- Model type: MLflow (`python_function`, `sklearn` flavors)
- Tags: `quality_gate=passed`, `promotion.target=azureml-online`
- Endpoint: `mlops-workshop-endpoint`
- Deployment: `green` (`Standard_DS3_v2`, one instance)
- Provisioning: succeeded
- Authentication: Microsoft Entra (`aad_token`)
- Traffic: `green=100`
- Scoring URI: `https://mlops-workshop-endpoint.eastus2.inference.ml.azure.com/score`
- Input/output collection: enabled at 100% sampling, hourly rolling
- Smoke result: one input row returned one prediction (`0`)

Model v2 exposed a broad scikit-learn dependency range during a pre-traffic
deployment health check. The release was rejected, the model contract was pinned
to the exact training version, v3 passed the independent quality gate, and a new
green slot was created. Traffic moved only after green succeeded and the failed
zero-traffic blue slot was retired.

## Repeatable verification

```bash
az ml workspace show -g rg-mlops-workshop -n aml-rzmlops804-7fubxe35du7ns
az ml model show -g rg-mlops-workshop -w aml-rzmlops804-7fubxe35du7ns \
  -n mlops-workshop-classifier -v 3
az ml online-endpoint show -g rg-mlops-workshop -w aml-rzmlops804-7fubxe35du7ns \
  -n mlops-workshop-endpoint
az ml online-deployment show -g rg-mlops-workshop -w aml-rzmlops804-7fubxe35du7ns \
  -e mlops-workshop-endpoint -n green
databricks jobs list-runs --job-id 1124521524808265 --limit 5
databricks tables list dbw_rzmlops804_7fubxe35du7ns mlops_workshop_dev
python scripts/smoke_test.py --subscription-id f121f4ce-c0e3-48c3-a6ba-c9c933daf5e4 \
  --resource-group rg-mlops-workshop --workspace aml-rzmlops804-7fubxe35du7ns \
  --endpoint mlops-workshop-endpoint --deployment green \
  --request samples/endpoint-request.json
```

No access tokens, keys, or secret-scope values are included in this evidence.
