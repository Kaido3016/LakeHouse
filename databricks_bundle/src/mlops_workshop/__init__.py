"""Core library for the Databricks -> Azure ML MLOps workshop.

This package is intentionally framework-light (scikit-learn + MLflow only) so
that every function can run identically on a laptop, in CI, or on a Databricks
cluster. It is imported both by the Databricks notebooks (via the Declarative
Automation Bundle) and by the local unit test suite in ``tests/``.
"""

from __future__ import annotations

__all__ = [
    "data",
    "train",
    "evaluate",
    "scoring",
    "drift",
    "mlflow_utils",
    "feature_store",
    "eda",
]

__version__ = "0.2.0"
