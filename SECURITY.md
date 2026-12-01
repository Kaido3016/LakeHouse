# Security policy

Do not open a public issue containing credentials, resource keys, access tokens,
customer data, private endpoint details, or exploitable configuration. Report
security concerns through the owning organization's private security channel.

This repository intentionally contains non-secret Azure resource names and IDs as
deployment evidence. They are not credentials. The following must never be
committed: Azure/Databricks tokens, service-principal secrets, endpoint keys,
workspace config files, `.env`, or payloads derived from client data.

Before production use, complete the hardening checklist in `infra/README.md`,
perform threat modeling, validate RBAC, configure private networking and
diagnostics, and obtain client approval for data residency and retention.
