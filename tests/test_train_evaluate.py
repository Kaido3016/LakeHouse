from mlops_workshop.data import prepare_dataset
from mlops_workshop.evaluate import evaluate_model, quality_gate
from mlops_workshop.train import build_pipeline, train_model


def test_training_pipeline_meets_demo_quality_gate():
    split = prepare_dataset()
    trained = train_model(split.x_train, split.y_train)
    metrics = evaluate_model(trained.pipeline, split.x_test, split.y_test)
    gate = quality_gate(metrics)
    assert gate.passed, gate.summary()
    assert metrics["accuracy"] >= 0.90
    assert trained.hyperparameters["random_state"] == 42


def test_pipeline_override_and_gate_failure_messages():
    pipeline = build_pipeline({"n_estimators": 10})
    assert pipeline.named_steps["classifier"].n_estimators == 10
    failed = quality_gate({"accuracy": 0.5, "f1": 0.5})
    assert not failed.passed
    assert "roc_auc" in failed.summary()
    passed = quality_gate({"accuracy": 1, "f1": 1, "roc_auc": 1})
    assert passed.summary().startswith("PASS")
