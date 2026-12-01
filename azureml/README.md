# Azure ML release assets

These YAML files make the serving contract easy to review in a pull request.
The release workflow uses `scripts/deploy_endpoint.py`, which resolves the newest
model version tagged `quality_gate=passed` instead of trusting a hard-coded version.

The default endpoint uses Microsoft Entra (`aad_token`) authentication. For a quick
facilitated workshop, `key` can be selected explicitly, but production consumers
should obtain Entra tokens and receive the narrow Azure RBAC permissions required
to invoke the endpoint.

## Manual CLI path

```bash
az ml online-endpoint create --file azureml/endpoint.yml \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --workspace-name "$AZUREML_WORKSPACE_NAME"

az ml online-deployment create --file azureml/deployment.yml --all-traffic \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --workspace-name "$AZUREML_WORKSPACE_NAME"
```

For normal releases, use `python scripts/deploy_endpoint.py ...` so the quality
tag is enforced before deployment.
