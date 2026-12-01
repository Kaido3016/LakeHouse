from types import SimpleNamespace

import pytest

from scripts.deploy_endpoint import select_quality_approved_model
from scripts.smoke_test import normalize_predictions


def test_release_selects_newest_approved_model():
    models = [
        SimpleNamespace(version="1", tags={"quality_gate": "passed"}),
        SimpleNamespace(version="2", tags={"quality_gate": "failed"}),
        SimpleNamespace(version="3", tags={"quality_gate": "passed"}),
    ]
    assert select_quality_approved_model(models).version == "3"
    with pytest.raises(RuntimeError, match="quality_gate"):
        select_quality_approved_model([SimpleNamespace(version="1", tags={})])


def test_smoke_response_normalization():
    assert normalize_predictions("[0]") == [0]
    assert normalize_predictions('{"predictions": [1]}') == [1]
    with pytest.raises(ValueError):
        normalize_predictions('{"result": 1}')
