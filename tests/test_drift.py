import pandas as pd
import pytest
from mlops_workshop.drift import compute_drift_report, population_stability_index


def test_identical_samples_have_zero_psi():
    series = pd.Series(range(100), dtype=float)
    assert population_stability_index(series, series) == pytest.approx(0.0)


def test_shifted_data_is_flagged_and_report_is_tabular():
    reference = pd.DataFrame({"a": range(100), "b": [1.0] * 100})
    current = pd.DataFrame({"a": range(100, 200), "b": [1.0] * 100})
    report = compute_drift_report(reference, current, ["a", "b"])
    assert report.any_critical
    assert report.any_warning
    assert set(report.to_frame().columns) == {"feature", "psi", "severity"}


def test_missing_feature_is_rejected():
    with pytest.raises(ValueError, match="not present"):
        compute_drift_report(pd.DataFrame({"a": [1]}), pd.DataFrame({"b": [1]}), ["a"])
