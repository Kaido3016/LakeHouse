"""Model training helpers.

Deliberately uses a small, fast, fully-deterministic scikit-learn pipeline
(standard scaling + gradient boosted trees) so the whole workshop lab runs in
seconds on a single-node cluster or a laptop, while still producing a
non-trivial MLflow signature and a realistic set of hyperparameters to tune.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

DEFAULT_HYPERPARAMS: dict[str, object] = {
    "n_estimators": 150,
    "max_depth": 3,
    "learning_rate": 0.1,
    "random_state": 42,
}


@dataclass(frozen=True)
class TrainedModel:
    """A fitted pipeline plus the hyperparameters used to produce it."""

    pipeline: Pipeline
    hyperparameters: dict[str, object] = field(default_factory=dict)


def build_pipeline(hyperparameters: dict[str, object] | None = None) -> Pipeline:
    """Construct an (unfitted) scaling + gradient boosting classifier pipeline."""
    params = {**DEFAULT_HYPERPARAMS, **(hyperparameters or {})}
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("classifier", GradientBoostingClassifier(**params)),
        ]
    )


def train_model(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    hyperparameters: dict[str, object] | None = None,
) -> TrainedModel:
    """Fit the pipeline on the training split and return the fitted model."""
    params = {**DEFAULT_HYPERPARAMS, **(hyperparameters or {})}
    pipeline = build_pipeline(params)
    pipeline.fit(x_train, y_train)
    return TrainedModel(pipeline=pipeline, hyperparameters=params)
