import json
import pathlib

import pytest
from fastapi.testclient import TestClient
from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool, load_holidays

from hk_rules_mcp.rules.cap462_carriage_goods_sea_hague_visby import evaluate

VECTORS = pathlib.Path("vectors/suites/cap462_carriage_goods_sea_hague_visby.json")


def test_vectors():
    data = json.loads(VECTORS.read_text())
    for case in data["vectors"]:
        result = evaluate(case["input"])
        for key, value in case["expect"].items():
            assert result[key] == value, (case["id"], key, result)


def test_validation():
    with pytest.raises(ValueError):
        evaluate({"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01", "packages": -1})
    with pytest.raises(ValueError):
        evaluate({"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01", "packages": True})
    with pytest.raises(ValueError):
        evaluate({"delivery_or_due_date": "not-a-date", "suit_date": "2025-02-01"})


def test_notice_prima_facie():
    result = evaluate({"delivery_or_due_date": "2025-01-01", "suit_date": "2025-02-01"})
    assert result["notice_timely"] is False
    assert result["prima_facie_delivery"] is True
    assert result["verification_tier"] == "tier3_lean4_proved"

TOOL = "hk_cap462_carriage_goods_sea_hague_visby_eval"

def test_endpoint_422():
    payloads = [{}, {'delivery_or_due_date': '2025-01-01'}, {'delivery_or_due_date': '2025-13-01', 'suit_date': '2025-02-01'}, {'delivery_or_due_date': '2025-01-01', 'suit_date': '2025-02-01', 'suit_date': '2025-13-01'}]
    for payload in payloads:
        RATE_LIMITER.configure(limit_rpm=None)
        try:
            with TestClient(app) as client:
                resp = client.post(f'/v1/eval/{TOOL}', json=payload)
            assert resp.status_code == 422, resp.text
        finally:
            RATE_LIMITER.configure(limit_rpm=None)
