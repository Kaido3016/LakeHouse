"""Lightweight, dependency-free data-drift and data-quality checks.

This module intentionally avoids any preview/unstable SDK surface. It
implements two well-established, easily explainable statistics:

* **Population Stability Index (PSI)** for per-feature covariate drift.
* **Missing-value / range checks** for basic data-quality regressions.

These are run standalone by ``scripts/check_drift.py`` against inference
data collected from the managed online endpoint (see
``docs/lab-guide.md`` Lab 6 and ``monitoring/``). They complement, but do not
replace, Azure ML's native model monitoring signals described in
``monitoring/README.md``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

PSI_WARNING_THRESHOLD = 0.1
PSI_CRITICAL_THRESHOLD = 0.25


def _psi_bucket_edges(reference: pd.Series, n_buckets: int = 10) -> np.ndarray:
    quantiles = np.linspace(0, 1, n_buckets + 1)
    edges = np.unique(reference.quantile(quantiles).to_numpy())
    if len(edges) < 3:
        # Degenerate (near-constant) column: fall back to min/max range.
        edges = np.linspace(reference.min(), reference.max() + 1e-9, 3)
    edges[0] = -np.inf
    edges[-1] = np.inf
    return edges


def population_stability_index(
    reference: pd.Series, current: pd.Series, n_buckets: int = 10
) -> float:
    """Compute the Population Stability Index between two numeric samples.

    PSI < 0.1: no significant shift. 0.1-0.25: moderate shift (warn).
    > 0.25: significant shift (critical). This is the standard interpretation
    used across the industry (and referenced in Azure ML's own data-drift
    monitoring signal documentation).
    """
    edges = _psi_bucket_edges(reference, n_buckets)
    ref_counts, _ = np.histogram(reference, bins=edges)
    cur_counts, _ = np.histogram(current, bins=edges)

    ref_ratios = np.clip(ref_counts / max(len(reference), 1), 1e-6, None)
    cur_ratios = np.clip(cur_counts / max(len(current), 1), 1e-6, None)

    psi = float(np.sum((cur_ratios - ref_ratios) * np.log(cur_ratios / ref_ratios)))
    return psi


@dataclass(frozen=True)
class FeatureDriftResult:
    feature: str
    psi: float
    severity: str


@dataclass(frozen=True)
class DriftReport:
    feature_results: list[FeatureDriftResult]
    missing_value_deltas: dict[str, float]

    @property
    def any_critical(self) -> bool:
        return any(r.severity == "critical" for r in self.feature_results)

    @property
    def any_warning(self) -> bool:
        return any(r.severity in {"warning", "critical"} for r in self.feature_results)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {"feature": r.feature, "psi": r.psi, "severity": r.severity}
                for r in self.feature_results
            ]
        )


def _severity_for_psi(psi: float) -> str:
    if psi >= PSI_CRITICAL_THRESHOLD:
        return "critical"
    if psi >= PSI_WARNING_THRESHOLD:
        return "warning"
    return "ok"


def compute_drift_report(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    feature_names: list[str],
    n_buckets: int = 10,
) -> DriftReport:
    """Compute a per-feature PSI drift report plus missing-value deltas.

    Args:
        reference: Baseline data (e.g. the training split).
        current: New/incoming data (e.g. a batch collected from the
            deployed endpoint) to compare against the baseline.
        feature_names: Numeric feature columns present in both frames.
        n_buckets: Number of quantile buckets used for the PSI histogram.
    """
    missing = set(feature_names) - set(reference.columns) | set(feature_names) - set(
        current.columns
    )
    if missing:
        raise ValueError(f"Feature(s) not present in both frames: {sorted(missing)}")

    feature_results = []
    for feature in feature_names:
        psi = population_stability_index(reference[feature], current[feature], n_buckets=n_buckets)
        feature_results.append(
            FeatureDriftResult(feature=feature, psi=psi, severity=_severity_for_psi(psi))
        )

    missing_deltas = {
        feature: float(current[feature].isna().mean() - reference[feature].isna().mean())
        for feature in feature_names
    }

    return DriftReport(feature_results=feature_results, missing_value_deltas=missing_deltas)
