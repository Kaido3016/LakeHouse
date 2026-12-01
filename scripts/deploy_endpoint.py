"""Deploy the newest quality-approved MLflow model to Azure ML."""

from __future__ import annotations

import argparse
import os
from collections.abc import Iterable

from azure.ai.ml import MLClient
from azure.ai.ml.entities import ManagedOnlineDeployment, ManagedOnlineEndpoint
from azure.core.exceptions import ResourceNotFoundError
from azure.identity import AzureCliCredential, DefaultAzureCredential


def _numeric_version(value: str | None) -> tuple[int, str]:
    text = value or "0"
    return (int(text), text) if text.isdigit() else (0, text)


def select_quality_approved_model(models: Iterable[object]) -> object:
    """Select the newest model whose explicit quality gate passed."""
    candidates = [
        model
        for model in models
        if (getattr(model, "tags", None) or {}).get("quality_gate") == "passed"
    ]
    if not candidates:
        raise RuntimeError("No registered model version has quality_gate=passed.")
    return max(candidates, key=lambda model: _numeric_version(getattr(model, "version", None)))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscription-id")
    parser.add_argument("--resource-group", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--model-name", default="mlops-workshop-classifier")
    parser.add_argument("--endpoint", default="mlops-workshop-endpoint")
    parser.add_argument("--deployment", default="blue")
    parser.add_argument("--instance-type", default="Standard_DS3_v2")
    parser.add_argument("--instance-count", type=int, default=1)
    parser.add_argument("--auth-mode", choices=["aad_token", "key"], default="aad_token")
    return parser


def build_credential(subscription_id: str | None) -> object:
    """Use workload identity in automation and an explicit CLI subscription locally."""
    if os.environ.get("AZURE_FEDERATED_TOKEN_FILE") or os.environ.get("AZURE_CLIENT_SECRET"):
        return DefaultAzureCredential(exclude_interactive_browser_credential=True)
    return AzureCliCredential(subscription=subscription_id)


def main() -> None:
    args = build_parser().parse_args()
    credential = build_credential(args.subscription_id)
    client = MLClient(
        credential=credential,
        subscription_id=args.subscription_id,
        resource_group_name=args.resource_group,
        workspace_name=args.workspace,
    )

    selected = select_quality_approved_model(client.models.list(name=args.model_name))
    try:
        endpoint = client.online_endpoints.get(args.endpoint)
        endpoint.auth_mode = args.auth_mode
        endpoint.description = "Azure ML serving endpoint for the Databricks-trained MLflow model."
        endpoint.tags = {**(endpoint.tags or {}), "solution": "databricks-azureml-mlops"}
    except ResourceNotFoundError:
        endpoint = ManagedOnlineEndpoint(
            name=args.endpoint,
            auth_mode=args.auth_mode,
            description="Azure ML serving endpoint for the Databricks-trained MLflow model.",
            tags={"solution": "databricks-azureml-mlops", "environment": "workshop"},
        )
    client.online_endpoints.begin_create_or_update(endpoint).result()

    deployment = ManagedOnlineDeployment(
        name=args.deployment,
        endpoint_name=args.endpoint,
        model=selected,
        instance_type=args.instance_type,
        instance_count=args.instance_count,
        app_insights_enabled=True,
        environment_variables={"MLFLOW_MODEL_FOLDER": "model"},
    )
    client.online_deployments.begin_create_or_update(deployment).result()

    endpoint = client.online_endpoints.get(args.endpoint)
    endpoint.traffic = {args.deployment: 100}
    client.online_endpoints.begin_create_or_update(endpoint).result()
    print(
        f"Deployed {args.model_name}:{selected.version} to {args.endpoint}/{args.deployment} "
        f"with auth_mode={args.auth_mode} and 100% traffic."
    )


if __name__ == "__main__":
    main()
