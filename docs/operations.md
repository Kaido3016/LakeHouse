# Operations and rollback runbook

## Release

1. CI passes lint, unit/contract tests, coverage, and Bicep compilation.
2. The Databricks bundle validates and deploys to the target.
3. The Lakeflow Job completes all five tasks.
4. The release script selects the highest version tagged `quality_gate=passed`.
5. Deploy to a non-live color (`green` when `blue` is live).
6. Invoke the deployment directly and inspect latency/error telemetry.
7. Shift a small percentage of traffic, observe, then move to 100%.

The workshop script defaults to one deployment at 100% for brevity. Production
automation should make canary percentages and observation windows explicit.

## Rollback

Rollback is a traffic operation, not a retraining operation:

```bash
export LAST_KNOWN_GOOD_DEPLOYMENT="blue" # replace with the retained healthy slot
az ml online-endpoint update -n "$AZUREML_ENDPOINT_NAME" \
  -g "$AZURE_RESOURCE_GROUP" -w "$AZUREML_WORKSPACE_NAME" \
  --traffic "$LAST_KNOWN_GOOD_DEPLOYMENT=100"
```

Then capture the incident, preserve the failed deployment logs, mark the model
version `deployment_status=rolled_back`, and fix forward. Delete the bad
deployment only after evidence is retained.

## Diagnostics

```bash
az ml online-deployment get-logs -n blue -e "$AZUREML_ENDPOINT_NAME" \
  -g "$AZURE_RESOURCE_GROUP" -w "$AZUREML_WORKSPACE_NAME"
databricks jobs list-runs --job-id "$DATABRICKS_JOB_ID" --limit 10
```

Watch availability, 4xx/5xx rates, p50/p95/p99 latency, throttling, instance
utilization, input schema errors, feature missingness, PSI, prediction
distribution, and delayed ground-truth performance when labels exist.

## Ownership

| Area | Primary owner | Escalation |
|---|---|---|
| Feature freshness and schema | Data engineering | Data platform owner |
| Model quality and drift | ML engineering | Model risk / product owner |
| Endpoint availability | ML platform / SRE | Azure platform owner |
| Identity and network | Cloud platform | Security |
| Business KPI | Product/domain owner | Executive sponsor |
