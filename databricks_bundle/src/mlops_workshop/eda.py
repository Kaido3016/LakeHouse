"""Reusable exploratory-data-analysis summaries for notebooks and CI."""

from __future__ import annotations

import pandas as pd


def class_balance(target: pd.Series) -> pd.DataFrame:
    """Return count and proportion by class, sorted by class value."""
    counts = target.value_counts(dropna=False).sort_index()
    return pd.DataFrame(
        {
            "class": counts.index.astype(str),
            "count": counts.to_numpy(),
            "proportion": (counts / max(len(target), 1)).to_numpy(),
        }
    )


def data_quality_summary(frame: pd.DataFrame) -> dict[str, float | int]:
    """Small set of durable quality indicators suitable for MLflow metrics."""
    numeric = frame.select_dtypes(include="number")
    return {
        "row_count": int(len(frame)),
        "column_count": int(frame.shape[1]),
        "duplicate_rows": int(frame.duplicated().sum()),
        "missing_cells": int(frame.isna().sum().sum()),
        "constant_numeric_columns": int((numeric.nunique(dropna=False) <= 1).sum()),
    }


def strongest_correlations(
    frame: pd.DataFrame, target_column: str, limit: int = 10
) -> pd.DataFrame:
    """Return absolute feature correlations with the target for EDA display."""
    if target_column not in frame:
        raise ValueError(f"target column '{target_column}' is missing")
    correlations = frame.select_dtypes(include="number").corr()[target_column].drop(target_column)
    ranked = correlations.reindex(correlations.abs().sort_values(ascending=False).index).head(limit)
    return ranked.rename("correlation").rename_axis("feature").reset_index()
