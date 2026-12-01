import json

import pandas as pd
import pytest
from mlops_workshop.scoring import (
    build_scoring_payload,
    build_scoring_request_json,
    parse_scoring_response,
)


def test_split_orientation_payload_and_serialization():
    frame = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]})
    payload = build_scoring_payload(frame)
    assert payload["input_data"]["columns"] == ["a", "b"]
    assert payload["input_data"]["data"] == [[1.0, 3.0], [2.0, 4.0]]
    assert json.loads(build_scoring_request_json(frame)) == payload


@pytest.mark.parametrize(
    ("body", "expected"),
    [("[0, 1]", [0, 1]), ('{"predictions": [1]}', [1])],
)
def test_response_parser_normalizes_supported_contracts(body, expected):
    assert parse_scoring_response(body) == expected


def test_response_parser_rejects_unknown_contracts():
    with pytest.raises(ValueError, match="Unrecognized"):
        parse_scoring_response('{"result": 1}')
    with pytest.raises(ValueError, match="list"):
        parse_scoring_response('{"predictions": 1}')
