"""Helpers for building and parsing Azure ML managed online endpoint requests.

Azure ML's MLflow no-code deployment scoring contract expects a pandas
DataFrame encoded as JSON. As of the 2026 docs (see
``docs/architecture.md`` and the workshop research notes), the "records"
JSON orientation is **deprecated** for MLflow-served models on Azure ML
online endpoints in favor of the "split" orientation. All request-building
helpers in this module therefore emit "split" orientation exclusively.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd


def build_scoring_payload(frame: pd.DataFrame) -> dict[str, Any]:
    """Build an Azure ML MLflow-deployment request body using "split" orientation.

    Shape (per Azure ML's documented MLflow scoring contract)::

        {"input_data": {"columns": [...], "index": [...], "data": [[...], ...]}}
    """
    split = json.loads(frame.to_json(orient="split"))
    # pandas' "split" orientation includes an "index" key; Azure ML's scoring
    # contract only requires "columns" and "data", but passing index through
    # is harmless and keeps the payload self-describing.
    return {"input_data": split}


def build_scoring_request_json(frame: pd.DataFrame) -> str:
    """Serialize a scoring payload to a JSON string ready for an HTTP POST body."""
    return json.dumps(build_scoring_payload(frame))


def parse_scoring_response(response_body: str) -> list[Any]:
    """Parse a managed online endpoint response body into a plain Python list.

    Azure ML MLflow no-code deployments return either a bare JSON list of
    predictions or, for some model flavors, a dict with a "predictions" key.
    This helper normalizes both shapes.
    """
    parsed = json.loads(response_body)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict) and "predictions" in parsed:
        predictions = parsed["predictions"]
        if not isinstance(predictions, list):
            raise ValueError("Expected 'predictions' field to be a list.")
        return predictions
    raise ValueError(f"Unrecognized scoring response shape: {type(parsed).__name__}")
