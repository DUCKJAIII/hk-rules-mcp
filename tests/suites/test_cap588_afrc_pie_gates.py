"""Unit, boundary-sweep, vector, and HTTP 422 validation tests for Cap. 588 AFRC PIE gates (#370)."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pytest

from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, TELEMETRY, app, execute_tool
from hk_rules_mcp.rules.cap588_afrc_pie_gates import (
    LEAN_THEOREMS,
    MAX_AMOUNT_CENTS,
    MAX_ENGAGEMENTS,
    SUBJECT_CATEGORIES,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = "hk_cap588_afrc_pie_eval"
VECTORS_PATH = REPO_ROOT / "vectors" / "suites" / "cap588_afrc_pie_gates.json"
PLUGIN_PATH = REPO_ROOT / "hk_rules_mcp" / "rules" / "cap588_afrc_pie_gates.py"


def _load_vectors() -> list[dict[str, Any]]:
    return json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]


def test_plugin_ast_zero_floats_and_no_subprocess() -> None:
    tree = ast.parse(PLUGIN_PATH.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise AssertionError(f"Float literal {node.value!r} at line {node.lineno}")
        if isinstance(node, ast.Name) and node.id == "float":
            raise AssertionError(f"float reference at line {node.lineno}")
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name != "subprocess"
        if isinstance(node, ast.ImportFrom):
            assert node.module != "subprocess"


@pytest.mark.parametrize("vec", _load_vectors(), ids=lambda v: v["id"])
def test_worked_vectors(vec: dict[str, Any]) -> None:
    assert vec["source_type"] == "clean_room_synthetic"
    res = execute_tool(vec["tool"], vec["input"])
    assert res["ok"] is True
    for k, expected in vec["expect"].items():
        assert res[k] == expected, (vec["id"], k, res[k], expected)
    assert res["lean_theorems"] == list(LEAN_THEOREMS)


def test_effective_date_cutoff_sweeps() -> None:
    # 2019-10-01 PIE regime cutoff
    for d, active, regime in (
        ("2019-09-30", False, "pre_2019_hkicpa_legacy"),
        ("2019-10-01", True, "frc_2019_pie_regime"),
        ("2019-10-02", True, "frc_2019_pie_regime"),
    ):
        for subj in ("pie_auditor", "registered_responsible_person"):
            res = execute_tool(TOOL, {"misconduct_date": d, "subject_category": subj})
            assert res["afrc_disciplinary_jurisdiction"] is active
            assert res["regime_applied"] == regime
            assert res["statutory_penalty_ceiling_cents"] == (1_000_000_000 if active else 0)

    # 2022-10-01 expanded CPA / practice-unit cutoff
    for d, active, regime in (
        ("2022-09-30", False, "frc_2019_pie_regime"),
        ("2022-10-01", True, "afrc_2022_expanded_regime"),
        ("2022-10-02", True, "afrc_2022_expanded_regime"),
    ):
        res = execute_tool(TOOL, {"misconduct_date": d, "subject_category": "cpa_or_practice_unit"})
        assert res["afrc_disciplinary_jurisdiction"] is active
        assert res["regime_applied"] == regime
        assert res["statutory_penalty_ceiling_cents"] == (50_000_000 if active else 0)

    # 2022-01-01 Schedule 7 levy cutoff
    for d, active in (
        ("2021-12-31", False),
        ("2022-01-01", True),
        ("2022-01-02", True),
    ):
        res = execute_tool(
            TOOL,
            {
                "misconduct_date": "2023-01-01",
                "subject_category": "pie_auditor",
                "levy_year_date": d,
                "pie_engagements_n": 1,
                "securities_consideration_cents": 100_000_000,
                "pie_annual_listing_fee_cents": 100_000_000,
            },
        )
        assert res["sch7_levies_active"] is active
        assert (res["pie_auditor_levy_total_cents"] > 0) is active
        assert (res["securities_tx_levy_per_side_cents"] > 0) is active
        assert (res["pie_listing_levy_cents"] > 0) is active


def test_disciplinary_ceiling_boundary_sweeps() -> None:
    # 3 * 333_333_333 = 999_999_999 <= 1_000_000_000 (floor binds)
    # 3 * 333_333_334 = 1_000_000_002 > 1_000_000_000 (3x multiplier binds)
    r_below = execute_tool(
        TOOL,
        {
            "misconduct_date": "2024-01-01",
            "subject_category": "pie_auditor",
            "profit_gained_or_loss_avoided_cents": 333_333_333,
            "proposed_penalty_cents": 1_000_000_000,
        },
    )
    assert r_below["ceiling_multiplier_binding"] is False
    assert r_below["statutory_penalty_ceiling_cents"] == 1_000_000_000
    assert r_below["within_statutory_ceiling"] is True
    assert r_below["penalty_excess_cents"] == 0

    r_above = execute_tool(
        TOOL,
        {
            "misconduct_date": "2024-01-01",
            "subject_category": "pie_auditor",
            "profit_gained_or_loss_avoided_cents": 333_333_334,
            "proposed_penalty_cents": 1_000_000_003,
        },
    )
    assert r_above["ceiling_multiplier_binding"] is True
    assert r_above["statutory_penalty_ceiling_cents"] == 1_000_000_002
    assert r_above["within_statutory_ceiling"] is False
    assert r_above["penalty_excess_cents"] == 1

    # CPA HK$500,000 +/- 1 cent sweep
    for proposed, ok, excess in (
        (49_999_999, True, 0),
        (50_000_000, True, 0),
        (50_000_001, False, 1),
    ):
        res = execute_tool(
            TOOL,
            {
                "misconduct_date": "2025-01-01",
                "subject_category": "cpa_or_practice_unit",
                "proposed_penalty_cents": proposed,
            },
        )
        assert res["within_statutory_ceiling"] is ok
        assert res["penalty_excess_cents"] == excess


def test_review_tribunal_21_day_boundary_sweep() -> None:
    base = {
        "misconduct_date": "2025-01-01",
        "subject_category": "pie_auditor",
        "notice_issued_date": "2026-06-01",
    }
    assert execute_tool(TOOL, base)["review_filing_status"] == "awaiting_filing"
    for filing, elapsed, within, status in (
        ("2026-06-21", 20, True, "timely_within_21_days"),
        ("2026-06-22", 21, True, "timely_within_21_days"),
        ("2026-06-23", 22, False, "late_time_barred"),
    ):
        res = execute_tool(TOOL, {**base, "review_filing_date": filing})
        assert res["review_deadline_date"] == "2026-06-22"
        assert res["review_days_elapsed"] == elapsed
        assert res["review_within_specified_period"] is within
        assert res["review_filing_status"] == status

    ext_res = execute_tool(
        TOOL,
        {**base, "review_filing_date": "2026-06-23", "extension_granted_good_cause": True},
    )
    assert ext_res["review_filing_status"] == "late_extended_good_cause"
    assert ext_res["review_within_specified_period"] is False


def test_levy_half_up_rounding_boundaries() -> None:
    # 0.00015% = 15 / 10_000_000 -> half-up threshold at amount * 15 = 5_000_000 -> amount = 333_334
    r_down = execute_tool(
        TOOL,
        {
            "misconduct_date": "2026-01-01",
            "subject_category": "pie_auditor",
            "securities_consideration_cents": 333_333,
            "pie_annual_listing_fee_cents": 11,
            "pie_engagements_n": 1,
            "pie_total_remuneration_cents": 340,
        },
    )
    # 333_333 * 15 = 4_999_995 < 5_000_000 -> 0
    assert r_down["securities_tx_levy_per_side_cents"] == 0
    # 11 * 42 = 462 < 500 -> 0
    assert r_down["pie_listing_levy_cents"] == 0
    # 340 * 147 = 49_980 < 50_000 -> 0
    assert r_down["pie_auditor_levy_variable_cents"] == 0

    r_up = execute_tool(
        TOOL,
        {
            "misconduct_date": "2026-01-01",
            "subject_category": "pie_auditor",
            "securities_consideration_cents": 333_334,
            "pie_annual_listing_fee_cents": 12,
            "pie_engagements_n": 1,
            "pie_total_remuneration_cents": 341,
        },
    )
    # 333_334 * 15 = 5_000_010 >= 5_000_000 -> 1
    assert r_up["securities_tx_levy_per_side_cents"] == 1
    assert r_up["securities_tx_levy_both_sides_cents"] == 2
    # 12 * 42 = 504 >= 500 -> 1
    assert r_up["pie_listing_levy_cents"] == 1
    # 341 * 147 = 50_127 >= 50_000 -> 1
    assert r_up["pie_auditor_levy_variable_cents"] == 1


def test_auditor_levy_opt_in_when_n_zero() -> None:
    r_off = execute_tool(
        TOOL,
        {
            "misconduct_date": "2026-01-01",
            "subject_category": "pie_auditor",
            "pie_engagements_n": 0,
            "compute_auditor_levy": False,
        },
    )
    assert r_off["pie_auditor_levy_total_cents"] == 0

    r_on = execute_tool(
        TOOL,
        {
            "misconduct_date": "2026-01-01",
            "subject_category": "pie_auditor",
            "pie_engagements_n": 0,
            "compute_auditor_levy": True,
        },
    )
    assert r_on["pie_auditor_levy_fixed_cents"] == 200_000
    assert r_on["pie_auditor_levy_variable_cents"] == 0
    assert r_on["pie_auditor_levy_total_cents"] == 200_000


def test_monotonicity_across_subjects_and_levies() -> None:
    for subj in SUBJECT_CATEGORIES:
        prev = execute_tool(
            TOOL,
            {
                "misconduct_date": "2026-01-01",
                "subject_category": subj,
                "profit_gained_or_loss_avoided_cents": 0,
            },
        )["statutory_penalty_ceiling_cents"]
        for benefit in (100_000_000, 333_333_334, 1_000_000_000, 5_000_000_000):
            curr = execute_tool(
                TOOL,
                {
                    "misconduct_date": "2026-01-01",
                    "subject_category": subj,
                    "profit_gained_or_loss_avoided_cents": benefit,
                },
            )["statutory_penalty_ceiling_cents"]
            assert curr >= prev
            prev = curr


def test_accounting_pack_lists_tool() -> None:
    try:
        RATE_LIMITER.configure(limit_rpm=None)
        TELEMETRY.reset()
        client = TestClient(app)
        resp = client.post("/mcp?packs=accounting", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert resp.status_code == 200
        names = {t["name"] for t in resp.json()["result"]["tools"]}
        assert TOOL in names
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"misconduct_date": "2026-02-30", "subject_category": "pie_auditor"},
        {"misconduct_date": "1899-12-31", "subject_category": "pie_auditor"},
        {"misconduct_date": "2101-01-01", "subject_category": "pie_auditor"},
        {"misconduct_date": "2026-01-01", "subject_category": "unknown_role"},
        {"misconduct_date": "2026-01-01", "subject_category": "pie_auditor", "proposed_penalty_cents": -1},
        {"misconduct_date": "2026-01-01", "subject_category": "pie_auditor", "proposed_penalty_cents": MAX_AMOUNT_CENTS + 1},
        {"misconduct_date": "2026-01-01", "subject_category": "pie_auditor", "pie_engagements_n": MAX_ENGAGEMENTS + 1},
        {"misconduct_date": "2026-01-01", "subject_category": "pie_auditor", "review_filing_date": "2026-02-01"},
        {
            "misconduct_date": "2026-01-01",
            "subject_category": "pie_auditor",
            "notice_issued_date": "2026-02-10",
            "review_filing_date": "2026-02-09",
        },
        {
            "misconduct_date": "2026-01-01",
            "subject_category": "pie_auditor",
            "extension_granted_good_cause": "yes",
        },
    ],
)
def test_http_422_bad_inputs(bad_payload: dict[str, Any]) -> None:
    try:
        RATE_LIMITER.configure(limit_rpm=None)
        TELEMETRY.reset()
        client = TestClient(app)
        resp = client.post(f"/v1/eval/{TOOL}", json=bad_payload)
        assert resp.status_code == 422, (bad_payload, resp.status_code, resp.text)
    finally:
        TELEMETRY.reset()
        RATE_LIMITER.configure(limit_rpm=None)
