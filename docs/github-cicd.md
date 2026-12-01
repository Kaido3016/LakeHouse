# GitHub Actions activation

The repository separates continuous integration from controlled delivery:

- `ci.yml` runs on pull requests and pushes to `main`.
- `deploy.yml` is an environment-gated release workflow for `dev` and `prod`.
- Azure authentication uses GitHub OIDC through `azure/login`; no Azure client
  secret is stored in GitHub.
- Databricks authentication supports `github-oidc` (preferred) or OAuth M2M as
  a compatibility fallback.

## GitHub environments

Create `dev` and `prod` environments. Require a reviewer for `prod`, restrict
deployment branches to `main`, and define these environment variables:

| Variable | Purpose |
|---|---|
| `AZURE_CLIENT_ID` | Client ID of the federated Azure workload identity |
| `AZURE_TENANT_ID` | Microsoft Entra tenant ID |
| `AZURE_SUBSCRIPTION_ID` | Target Azure subscription |
| `AZURE_RESOURCE_GROUP` | Resource group containing Azure ML |
| `AZUREML_WORKSPACE_NAME` | Azure ML MLflow/registry/serving workspace |
| `DATABRICKS_HOST` | Azure Databricks workspace URL |
| `DATABRICKS_CATALOG` | Unity Catalog catalog used by the bundle |
| `DATABRICKS_AUTH_TYPE` | `github-oidc` when federation is configured |
| `DATABRICKS_CLIENT_ID` | Databricks service-principal application ID |

Only the OAuth M2M fallback needs the environment secret
`DATABRICKS_CLIENT_SECRET`. Do not create it when GitHub OIDC federation is
enabled.

## Federated subjects

Use an Azure federated credential per GitHub environment:

```text
repo:<owner>/<repository>:environment:dev
repo:<owner>/<repository>:environment:prod
```

Use the same repository/environment boundary in the Databricks federation
policy. Grant each workload identity only the Azure and Unity Catalog
permissions required by its target. Infrastructure reconciliation should use a
separate elevated environment or approval gate instead of broadening the normal
model-release identity.

## Release behavior

The delivery workflow:

1. authenticates to Azure and Databricks;
2. optionally reconciles Bicep infrastructure;
3. deploys and runs the Databricks bundle;
4. registers the MLflow model in Azure ML;
5. selects only a model tagged `quality_gate=passed`;
6. creates a managed online deployment and shifts traffic after provisioning;
7. invokes the live endpoint and validates the response contract.

Keep production environment approval enabled even when development promotion is
automatic. A model-quality gate is necessary, but it is not a substitute for a
release authorization boundary.
