from types import SimpleNamespace

import pytest
from mlops_workshop.mlflow_utils import (
    AzureMlWorkspaceConfig,
    MissingConfigurationError,
    build_service_principal_env,
    configure_exclusive_azureml_tracking,
    get_aml_mlflow_tracking_uri,
    workshop_run,
)


def test_workspace_config_from_environment(monkeypatch):
    monkeypatch.setenv("AZURE_SUBSCRIPTION_ID", "sub")
    monkeypatch.setenv("AZURE_RESOURCE_GROUP", "rg")
    monkeypatch.setenv("AZUREML_WORKSPACE_NAME", "ws")
    assert AzureMlWorkspaceConfig.from_env().workspace_name == "ws"
    monkeypatch.delenv("AZURE_RESOURCE_GROUP")
    with pytest.raises(MissingConfigurationError, match="AZURE_RESOURCE_GROUP"):
        AzureMlWorkspaceConfig.from_env()


def test_tracking_override_and_service_principal_environment(monkeypatch):
    uri = "azureml://example"
    monkeypatch.setenv("AZUREML_TRACKING_URI", uri)
    assert get_aml_mlflow_tracking_uri() == uri
    monkeypatch.setenv("AZUREML_TRACKING_URI", "https://wrong")
    with pytest.raises(ValueError, match="azureml://"):
        get_aml_mlflow_tracking_uri()
    env = build_service_principal_env("tenant", "client", "secret")
    assert env["AZURE_CLIENT_SECRET"] == "secret"
    with pytest.raises(MissingConfigurationError):
        build_service_principal_env("tenant", "", "secret")


def test_configure_sets_both_tracking_and_registry(monkeypatch):
    import mlflow

    calls = []
    monkeypatch.setattr(
        "mlops_workshop.mlflow_utils.get_aml_mlflow_tracking_uri", lambda config=None: "azureml://x"
    )
    monkeypatch.setattr(mlflow, "set_tracking_uri", lambda value: calls.append(("tracking", value)))
    monkeypatch.setattr(mlflow, "set_registry_uri", lambda value: calls.append(("registry", value)))
    assert configure_exclusive_azureml_tracking() == "azureml://x"
    assert calls == [("tracking", "azureml://x"), ("registry", "azureml://x")]


def test_workshop_run_resumes_seed_run_and_sets_step_tags(monkeypatch):
    import mlflow

    tags = []
    ended = []
    fake_run = SimpleNamespace(info=SimpleNamespace(run_id="run-1"))
    monkeypatch.setenv("MLFLOW_RUN_ID", "run-1")
    monkeypatch.setenv("MLFLOW_TRACKING_TOKEN", "token")
    monkeypatch.setattr(mlflow, "start_run", lambda **kwargs: fake_run)
    monkeypatch.setattr(mlflow, "set_tag", lambda key, value: tags.append((key, value)))
    with workshop_run("data-prep") as run:
        assert run is fake_run
        ended.append(True)
    assert ended
    assert tags[-1] == ("workshop.step.data_prep", "completed")
