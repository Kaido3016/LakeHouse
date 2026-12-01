import pandas as pd
import pytest
from mlops_workshop.eda import class_balance, data_quality_summary, strongest_correlations


def test_eda_summaries_are_small_and_deterministic():
    frame = pd.DataFrame({"x": [0, 1, 2, 3], "y": [0, 2, 4, 6], "target": [0, 0, 1, 1]})
    balance = class_balance(frame["target"])
    quality = data_quality_summary(frame)
    correlations = strongest_correlations(frame, "target", limit=1)
    assert balance["count"].tolist() == [2, 2]
    assert quality["row_count"] == 4
    assert quality["missing_cells"] == 0
    assert len(correlations) == 1


def test_correlations_require_target():
    with pytest.raises(ValueError, match="missing"):
        strongest_correlations(pd.DataFrame({"x": [1]}), "target")
