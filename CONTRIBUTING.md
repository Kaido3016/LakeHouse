# Contributing

1. Create a focused branch.
2. Run `make setup` once, then `make lint`, `make test`, and `make validate-infra`.
3. Never commit `.env`, Databricks profiles, Azure config, access tokens, keys,
   client data, or generated endpoint payloads containing sensitive values.
4. Update architecture and demo documentation when behavior changes.
5. Keep quality thresholds explicit; a pull request must not silently weaken them.
6. Use a manual, environment-approved deployment workflow for cloud releases.

Pull requests should explain the outcome, test evidence, cloud impact, rollback
path, and whether the change alters cost, identity, networking, or data handling.
