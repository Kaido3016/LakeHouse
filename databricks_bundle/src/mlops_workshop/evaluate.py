"""Model evaluation and the promotion "quality gate".

The quality gate is the deliberately simple, explicit decision point between
Databricks training and Azure ML promotion: it takes a metrics dict and a set
of minimum thresholds and returns a clear pass/fail decision plus the reasons,
so it can be logged, unit tested, and reused unchanged from a Databricks job,
a local notebook, or CI.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

DEFAULT_QUALITY_THRESHOLDS: dict[str, float] = {
    "accuracy": 0.90,
    "f1": 0.90,
    "roc_auc": 0.95,
}


def evaluate_model(pipeline: Pipeline, x_test: pd.DataFrame, y_test: pd.Series) -> dict[str, float]:
    """Compute standard binary-classification metrics on the held-out test split."""
    predictions = pipeline.predict(x_test)
    probabilities = pipeline.predict_proba(x_test)[:, 1]
    return {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1": float(f1_score(y_test, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
    }


@dataclass(frozen=True)
class QualityGateResult:
    """Outcome of comparing evaluation metrics against minimum thresholds."""

    passed: bool
    metrics: dict[str, float]
    thresholds: dict[str, float]
    failures: list[str] = field(default_factory=list)

    def summary(self) -> str:
        if self.passed:
            return "PASS: all quality-gate thresholds met."
        joined = "; ".join(self.failures)
        return f"FAIL: {joined}"


def quality_gate(
    metrics: dict[str, float],
    thresholds: dict[str, float] | None = None,
) -> QualityGateResult:
    """Evaluate ``metrics`` against ``thresholds`` (defaults: see
    ``DEFAULT_QUALITY_THRESHOLDS``) and return a structured pass/fail result.

    Any threshold key missing from ``metrics`` is treated as a failure so a
    misconfigured job cannot silently skip a check.
    """
    active_thresholds = {**DEFAULT_QUALITY_THRESHOLDS, **(thresholds or {})}
    failures: list[str] = []
    for metric_name, minimum in active_thresholds.items():
        value = metrics.get(metric_name)
        if value is None:
            failures.append(f"metric '{metric_name}' was not provided")
        elif value < minimum:
            failures.append(f"{metric_name}={value:.4f} is below required minimum {minimum:.4f}")

    return QualityGateResult(
        passed=len(failures) == 0,
        metrics=metrics,
        thresholds=active_thresholds,
        failures=failures,
    )
