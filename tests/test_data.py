import pandas as pd
import pytest
from mlops_workshop.data import (
    inject_drift,
    load_breast_cancer_frame,
    load_synthetic_frame,
    prepare_dataset,
    summarize_numeric_columns,
)


def test_breast_cancer_dataset_is_local_and_sanitized():
    frame = load_breast_cancer_frame()
    assert frame.shape == (569, 31)
    assert "mean_radius" in frame
    assert not any(" " in name for name in frame.columns)


def test_dataset_split_is_reproducible_and_stratified():
    first = prepare_dataset()
    second = prepare_dataset()
    pd.testing.assert_frame_equal(first.x_train, second.x_train)
    pd.testing.assert_series_equal(first.y_test, second.y_test)
    assert len(first.x_train) == 455
    assert len(first.x_test) == 114
    assert set(first.y_train.unique()) == {0, 1}


def test_synthetic_and_unknown_sources():
    synthetic = load_synthetic_frame(n_samples=50, n_features=10, n_informative=5)
    assert synthetic.shape == (50, 11)
    assert prepare_dataset(source="synthetic").x_train.shape[1] == 15
    with pytest.raises(ValueError, match="Unknown dataset source"):
        prepare_dataset(source="remote")


def test_summary_and_drift_injection_do_not_mutate_input():
    split = prepare_dataset()
    original = split.x_test.copy()
    summary = summarize_numeric_columns(split.x_train, split.feature_names)
    shifted = inject_drift(split.x_test, split.feature_names, shift=2.0, fraction=0.2)
    assert set(summary.columns) == {"feature", "mean", "std", "min", "max"}
    pd.testing.assert_frame_equal(split.x_test, original)
    assert not shifted.equals(original)
