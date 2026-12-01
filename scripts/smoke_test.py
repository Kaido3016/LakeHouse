"""Invoke an Azure ML endpoint and validate its MLflow response contract."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from azure.ai.ml import MLClient
from azure.identity import AzureCliCredential, DefaultAzureCredential


def normalize_predictions(body: str) -> list[object]:
    parsed = json.loads(body)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict) and isinstance(parsed.get("predictions"), list):
        return parsed["predictions"]
    raise ValueError(f"Unexpected response contract: {parsed!r}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscription-id")
    parser.add_argument("--resource-group", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--endpoint", default="mlops-workshop-endpoint")
    parser.add_argument("--deployment")
    parser.add_argument("--request", type=Path, required=True)
    return parser


def build_credential(subscription_id: str | None) -> object:
    """Use workload identity in automation and an explicit CLI subscription locally."""
    if os.environ.get("AZURE_FEDERATED_TOKEN_FILE") or os.environ.get("AZURE_CLIENT_SECRET"):
        return DefaultAzureCredential(exclude_interactive_browser_credential=True)
    return AzureCliCredential(subscription=subscription_id)


def main() -> None:
    args = build_parser().parse_args()
    client = MLClient(
        credential=build_credential(args.subscription_id),
        subscription_id=args.subscription_id,
        resource_group_name=args.resource_group,
        workspace_name=args.workspace,
    )
    request = json.loads(args.request.read_text(encoding="utf-8"))
    expected_rows = len(request["input_data"]["data"])
    response = client.online_endpoints.invoke(
        endpoint_name=args.endpoint,
        deployment_name=args.deployment,
        request_file=str(args.request),
    )
    predictions = normalize_predictions(response)
    if len(predictions) != expected_rows:
        raise RuntimeError(f"Expected {expected_rows} predictions, received {len(predictions)}")
    print(json.dumps({"endpoint": args.endpoint, "predictions": predictions}, indent=2))


if __name__ == "__main__":
    main()
