"""Prepare the short-lived delegated-auth fallback for a live workshop run.

Production automation should use a service principal or workload identity.
This script is for constrained demo tenants: it creates an Azure ML MLflow
seed run, stores a short-lived delegated token in Databricks Secrets, and
prints only the non-secret run ID.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from urllib.parse import urlparse

import mlflow
from azure.identity import AzureCliCredential
from azureml.mlflow._internal.service_context_loader import _AzureMLServiceContextLoader
from azureml.mlflow._internal.utils import ServiceContext


def put_databricks_secret(scope: str, key: str, value: str) -> None:
    subprocess.run(
        ["databricks", "secrets", "put-secret", scope, key],
        input=value,
        text=True,
        check=True,
        capture_output=True,
    )


def register_cli_credential(
    tracking_uri: str, subscription_id: str, credential: AzureCliCredential
) -> None:
    """Bind Azure MLflow to the explicitly selected Azure CLI subscription.

    The Azure MLflow plugin otherwise builds its own DefaultAzureCredential,
    which follows the mutable Azure CLI default subscription. This adapter is
    intentionally limited to the delegated workshop fallback; production uses
    workload identity and does not need it.
    """
    parsed = urlparse(tracking_uri)
    match = re.search(
        r"/resourceGroups/([^/]+)/providers/"
        r"Microsoft\.MachineLearningServices/workspaces/([^/]+)",
        parsed.path,
        flags=re.IGNORECASE,
    )
    if not match:
        raise ValueError("The tracking URI does not identify an Azure ML workspace.")
    resource_group, workspace_name = match.groups()
    context = ServiceContext(
        host_url=f"https://{parsed.netloc}",
        subscription_id=subscription_id,
        workspace_name=workspace_name,
        resource_group_name=resource_group,
        auth=credential,
    )
    _AzureMLServiceContextLoader.add_service_context(tracking_uri, context)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracking-uri", required=True)
    parser.add_argument("--subscription-id", required=True)
    parser.add_argument("--experiment", default="mlops-workshop-dev")
    parser.add_argument("--scope", default="mlops-workshop-secrets")
    parser.add_argument("--secret-key", default="azureml-access-token")
    args = parser.parse_args()

    credential = AzureCliCredential(subscription=args.subscription_id)
    register_cli_credential(args.tracking_uri, args.subscription_id, credential)
    token = credential.get_token("https://ml.azure.com/.default").token
    os.environ["MLFLOW_TRACKING_TOKEN"] = token
    mlflow.set_tracking_uri(args.tracking_uri)
    mlflow.set_registry_uri(args.tracking_uri)
    experiment = mlflow.set_experiment(args.experiment)
    with mlflow.start_run(
        experiment_id=experiment.experiment_id, run_name="workshop-orchestration"
    ) as run:
        mlflow.set_tags(
            {"auth.path": "short-lived-delegated-workshop", "orchestrator": "databricks"}
        )
        run_id = run.info.run_id

    put_databricks_secret(args.scope, args.secret_key, token)
    print(run_id)


if __name__ == "__main__":
    main()
