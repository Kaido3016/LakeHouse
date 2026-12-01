# Infrastructure as code

`main.bicep` is subscription-scoped so it can create the resource group and
the complete Azure ML + Databricks platform in one idempotent deployment.
The checked-in workshop parameter file points at the verified live resources;
create an environment-specific `.bicepparam` file for another client.

```bash
az bicep build --file infra/main.bicep
az deployment sub what-if --location eastus2 \
  --template-file infra/main.bicep \
  --parameters infra/parameters/workshop.bicepparam
az deployment sub create --location eastus2 \
  --template-file infra/main.bicep \
  --parameters infra/parameters/workshop.bicepparam
```

Unity Catalog metastore assignment is an Azure Databricks **account-level**
operation and is therefore validated after ARM provisioning. The Databricks
bundle fails clearly if the selected catalog is unavailable.

## Demo defaults versus production

| Concern | Workshop default | Production recommendation |
|---|---|---|
| Network | Public endpoints | VNet-injected Databricks, Azure ML managed network, private endpoints, private DNS |
| Identity | User/delegated fallback is supported | Service principals or managed workload identities; least-privilege RBAC |
| Storage auth | Shared key compatible | Identity-based datastore access and disabled shared-key access |
| Registry | Workspace registry | Azure ML Registry for promotion across dev/test/prod workspaces |
| Endpoint | One CPU instance | Autoscale, blue/green, zone-aware quota plan, SLO alerts |
| Encryption | Platform-managed keys | Customer-managed keys where policy requires them |

## Production hardening

Before a customer production launch, move the security boundary into code:

- set Databricks `enableNoPublicIp` and use secure cluster connectivity;
- enable Azure ML managed virtual network isolation and approved outbound rules;
- create private endpoints for Azure ML, Storage, Key Vault, and ACR;
- use managed identities for storage and registry access;
- enforce diagnostic settings, Defender for Cloud, Azure Policy, locks, budgets,
  and environment-separated subscriptions;
- change the endpoint to AAD auth and grant invocation with narrow custom RBAC;
- use an Azure ML Registry when promoting across isolated workspaces.

The public workshop defaults are intentional for a portable demonstration,
not a claim that public networking is the desired client production posture.
