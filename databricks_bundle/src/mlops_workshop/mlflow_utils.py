"""Helpers for pointing MLflow (running on Azure Databricks) at Azure ML.

Implements the "exclusive tracking" pattern documented for Azure ML +
Azure Databricks in 2026 (see ``docs/architecture.md`` for the full
citation): rather than relying on the ADB workspace's one-click "Link Azure
Machine Learning workspace" dual-tracking integration, the workshop resolves
the Azure ML MLflow tracking URI explicitly via the ``azure-ai-ml`` SDK and
calls ``mlflow.set_tracking_uri`` / ``mlflow.set_registry_uri`` directly.

Exclusive tracking is required (not just preferred) whenever the Azure ML
workspace is private-link enabled -- dual-tracking is not supported in that
configuration regardless of Databricks VNet injection. See
``infra/README.md`` "Production hardening" section.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass


class MissingConfigurationError(RuntimeError):
    """Raised when a required environment variable is not set."""


@dataclass(frozen=True)
class AzureMlWorkspaceConfig:
    """Identifies the target Azure ML workspace. Populated from environment
    variables so no identifiers are hard-coded in notebooks or bundle YAML."""

    subscription_id: str
    resource_group: str
    workspace_name: str

    @classmethod
    def from_env(cls) -> AzureMlWorkspaceConfig:
        required = {
            "AZURE_SUBSCRIPTION_ID": "subscription_id",
            "AZURE_RESOURCE_GROUP": "resource_group",
            "AZUREML_WORKSPACE_NAME": "workspace_name",
        }
        values: dict[str, str] = {}
        missing: list[str] = []
        for env_var, field_name in required.items():
            value = os.environ.get(env_var)
            if not value:
                missing.append(env_var)
            else:
                values[field_name] = value
        if missing:
            raise MissingConfigurationError(
                "Missing required environment variable(s): " + ", ".join(missing)
            )
        return cls(**values)


def get_aml_mlflow_tracking_uri(config: AzureMlWorkspaceConfig | None = None) -> str:
    """Resolve the Azure ML workspace's MLflow tracking URI via the SDK.

    Requires ``azure-ai-ml`` and ``azure-identity`` to be installed (both are
    declared in ``pyproject.toml``). Uses ``DefaultAzureCredential`` so the
    same code authenticates via the workshop service principal environment
    variables ``AZURE_TENANT_ID`` / ``AZURE_CLIENT_ID`` /
    ``AZURE_CLIENT_SECRET``. Local scripts can also use the Azure CLI
    credential after ``az login``. This helper deliberately does not enable
    interactive-browser fallback because bundle jobs are headless.
    """
    tracking_uri_override = os.environ.get("AZUREML_TRACKING_URI")
    if tracking_uri_override:
        if not tracking_uri_override.startswith("azureml://"):
            raise ValueError("AZUREML_TRACKING_URI must start with 'azureml://'.")
        return tracking_uri_override

    # Imported lazily so this module can be unit tested without the Azure SDK
    # installed, and so the Databricks driver only pays the import cost when
    # a run actually needs to talk to Azure ML.
    from azure.ai.ml import MLClient
    from azure.identity import DefaultAzureCredential

    cfg = config or AzureMlWorkspaceConfig.from_env()
    ml_client = MLClient(
        credential=DefaultAzureCredential(),
        subscription_id=cfg.subscription_id,
        resource_group_name=cfg.resource_group,
        workspace_name=cfg.workspace_name,
    )
    workspace = ml_client.workspaces.get(cfg.workspace_name)
    tracking_uri = workspace.mlflow_tracking_uri
    if not tracking_uri:
        raise RuntimeError(
            f"Workspace '{cfg.workspace_name}' did not return an mlflow_tracking_uri; "
            "verify the workspace exists and the caller has Reader access."
        )
    return tracking_uri


def configure_exclusive_azureml_tracking(config: AzureMlWorkspaceConfig | None = None) -> str:
    """Point the current MLflow client exclusively at Azure ML (tracking + registry).

    Returns the resolved tracking URI for logging/diagnostics. Safe to call
    once per Databricks cluster/session; downstream ``mlflow.start_run()``
    calls will log to Azure ML only (no dual-tracking).
    """
    import mlflow

    tracking_uri = get_aml_mlflow_tracking_uri(config)
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_registry_uri(tracking_uri)
    return tracking_uri


@contextmanager
def workshop_run(run_name: str) -> Iterator[object]:
    """Start a normal run or resume the short-lived validation run.

    The validation token path requires ``MLFLOW_RUN_ID`` for Azure MLflow
    authentication. That run is created and completed locally before the
    Databricks job starts, so Databricks must not try to terminate it again.
    """
    import mlflow

    run_id = os.environ.get("MLFLOW_RUN_ID")
    token = os.environ.get("MLFLOW_TRACKING_TOKEN")
    if run_id and token:
        run = mlflow.start_run(run_id=run_id)
        step_tag = f"workshop.step.{run_name.replace('-', '_')}"
        mlflow.set_tag(step_tag, "started")
        try:
            yield run
        except Exception:
            mlflow.set_tag(step_tag, "failed")
            raise
        else:
            mlflow.set_tag(step_tag, "completed")
        return

    with mlflow.start_run(run_name=run_name) as run:
        yield run


def build_service_principal_env(
    tenant_id: str, client_id: str, client_secret: str
) -> dict[str, str]:
    """Return the environment-variable mapping ``DefaultAzureCredential`` expects
    for unattended (job/pipeline) authentication.

    Callers are responsible for sourcing ``client_secret`` from a Databricks
    secret scope -- never a literal in code or YAML.
    This helper only assembles the dict; it never logs or persists it.
    """
    if not (tenant_id and client_id and client_secret):
        raise MissingConfigurationError("tenant_id, client_id, and client_secret are all required.")
    return {
        "AZURE_TENANT_ID": tenant_id,
        "AZURE_CLIENT_ID": client_id,
        "AZURE_CLIENT_SECRET": client_secret,
    }
