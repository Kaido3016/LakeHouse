"""Deterministic dataset loading for the workshop.

We use scikit-learn's built-in breast cancer classification dataset
(``sklearn.datasets.load_breast_cancer``) as the primary path because it ships
with scikit-learn itself (no network download, no external files) and is a
realistic binary classification problem. A purely synthetic
``make_classification`` fallback is provided for environments where extra
determinism or a larger/configurable dataset is preferred (for example, a
facilitator who wants to demonstrate data drift with a second, deliberately
shifted synthetic batch).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.datasets import load_breast_cancer, make_classification
from sklearn.model_selection import train_test_split

RANDOM_STATE = 42
TARGET_COLUMN = "target"


@dataclass(frozen=True)
class DatasetSplit:
    """Train/test split with feature names retained for signatures and drift checks."""

    x_train: pd.DataFrame
    x_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    feature_names: list[str]


def load_breast_cancer_frame() -> pd.DataFrame:
    """Load the built-in scikit-learn breast cancer dataset as a single DataFrame.

    No network access or external files are required: the dataset is bundled
    with scikit-learn.
    """
    bunch = load_breast_cancer(as_frame=True)
    frame = bunch.frame.copy()
    frame.columns = [str(c).replace(" ", "_") for c in frame.columns]
    frame = frame.rename(columns={"target": TARGET_COLUMN})
    return frame


def load_synthetic_frame(
    n_samples: int = 1000,
    n_features: int = 15,
    n_informative: int = 8,
    class_sep: float = 1.5,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Generate a deterministic synthetic binary classification dataset.

    Useful for demonstrating data/label drift by generating a second batch
    with a different ``random_state`` or ``class_sep`` and comparing it
    against the training baseline (see ``mlops_workshop.drift``).
    """
    x, y = make_classification(
        n_samples=n_samples,
        n_features=n_features,
        n_informative=n_informative,
        n_redundant=2,
        class_sep=class_sep,
        random_state=random_state,
    )
    columns = [f"feature_{i:02d}" for i in range(n_features)]
    frame = pd.DataFrame(x, columns=columns)
    frame[TARGET_COLUMN] = y
    return frame


def prepare_dataset(
    source: str = "breast_cancer",
    test_size: float = 0.2,
    random_state: int = RANDOM_STATE,
) -> DatasetSplit:
    """Load a dataset by name and return a deterministic train/test split.

    Args:
        source: ``"breast_cancer"`` (default, scikit-learn built-in) or
            ``"synthetic"`` (generated via ``make_classification``).
        test_size: Fraction of rows held out for the test split.
        random_state: Seed used for both dataset generation (when synthetic)
            and the train/test split, so results are reproducible.
    """
    if source == "breast_cancer":
        frame = load_breast_cancer_frame()
    elif source == "synthetic":
        frame = load_synthetic_frame(random_state=random_state)
    else:
        raise ValueError(f"Unknown dataset source '{source}'. Use 'breast_cancer' or 'synthetic'.")

    feature_names = [c for c in frame.columns if c != TARGET_COLUMN]
    x = frame[feature_names]
    y = frame[TARGET_COLUMN]

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )
    return DatasetSplit(
        x_train=x_train.reset_index(drop=True),
        x_test=x_test.reset_index(drop=True),
        y_train=y_train.reset_index(drop=True),
        y_test=y_test.reset_index(drop=True),
        feature_names=feature_names,
    )


def summarize_numeric_columns(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Return per-column mean/std/min/max, used both as a data-prep sanity report
    and as the statistical baseline for the drift job."""
    stats = frame[columns].agg(["mean", "std", "min", "max"]).T
    stats.index.name = "feature"
    return stats.reset_index()


def inject_drift(
    frame: pd.DataFrame,
    feature_names: list[str],
    shift: float = 1.0,
    fraction: float = 0.35,
) -> pd.DataFrame:
    """Return a copy of ``frame`` with a synthetic covariate shift applied.

    Shifts a fraction of the numeric feature columns by ``shift`` standard
    deviations. Used in the lab to generate a deliberately drifted inference
    batch so the drift-check job in ``scripts/check_drift.py`` has something
    to detect without needing a second real dataset.
    """
    drifted = frame.copy()
    rng = np.random.default_rng(RANDOM_STATE)
    n_shifted = max(1, int(len(feature_names) * fraction))
    shifted_features = rng.choice(feature_names, size=n_shifted, replace=False)
    for feature in shifted_features:
        std = drifted[feature].std() or 1.0
        drifted[feature] = drifted[feature] + (shift * std)
    return drifted
