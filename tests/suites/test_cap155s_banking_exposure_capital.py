"""Unit, boundary-sweep, monotonicity, HTTP 422, and pin-integrity tests for Cap. 155 / Cap. 155S (#368)."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool  # noqa: E402
from hk_rules_mcp.rules.cap155s_banking_exposure_capital import (  # noqa: E402
    FACT_FILE,
    LEAN_THEOREMS,
    MAX_AMOUNT_CENTS,
    MAX_MONTHS,
    RULE_ID,
    STATUTORY_CUTOFFS,
)

TOOL = "hk_cap155s_banking_exposure_eval"
LB_FLOOR = 30_000_000_000
RLB_FLOOR = 10_000_000_000
DTC_FLOOR = 2_500_000_000
RLB_MIN_DEP = 50_000_000
DTC_MIN_DEP = 10_000_000
ASCP_PRE_2026 = 1_000_000_000
ASCP_2026 = 2_000_000_000


def _base(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "assessment_date": "2026-06-01",
        "ai_tier": "licensed_bank",
        "paid_up_capital_cents": LB_FLOOR,
        "deposit_amount_cents": 0,
        "deposit_maturity_months": 0,
        "tier1_capital_cents": 1_000_000_000_000,
        "single_counterparty_exposure_cents": 0,
        "is_local_gsib": False,
        "counterparty_is_gsib": False,
        "equity_exposure_cents": 0,
        "connected_parties_total_exposure_cents": 0,
        "connected_natural_persons_total_exposure_cents": 0,
        "single_connected_natural_person_exposure_cents": 0,
    }
    payload.update(overrides)
    return payload


def test_cap155s_fact_pin_and_metadata_integrity() -> None:
    fact_path = REPO_ROOT / FACT_FILE
    pin_path = REPO_ROOT / "facts" / "pins" / "cap155s_banking_exposure_capital.json"
    raw = fact_path.read_bytes()
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    facts = json.loads(raw.decode("utf-8"))
    assert pin["sha256"] == hashlib.sha256(raw).hexdigest()
    assert pin["bytes"] == len(raw)
    assert pin["authority_class"] == "hksar_statute"
    assert pin["content_kind"] == "clean_room_parameters"
    assert pin["upstream_url"].startswith("https://")
    assert "covered_until" not in facts
    assert "coverage_kind" not in facts
    assert STATUTORY_CUTOFFS["cap155s_exposure_limits_commencement"] == "2019-07-01"
    assert STATUTORY_CUTOFFS["cap155s_ln152_2025_ascp_20m_commencement"] == "2026-01-01"


def test_cap155s_vectors_all_pass() -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap155s_banking_exposure_capital.json").read_text(encoding="utf-8")
    )
    assert len(vec_doc["vectors"]) >= 8
    seen_ids: set[str] = set()
    for vec in vec_doc["vectors"]:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["source_type"] == "clean_room_synthetic"
        res = execute_tool(vec["tool"], vec["input"])
        assert res["rule_id"] == RULE_ID
        assert res["lean_theorems"] == list(LEAN_THEOREMS)
        for key, expected in vec["expect"].items():
            assert res[key] == expected, (vec["id"], key, res[key], expected)


@pytest.mark.parametrize(
    ("tier", "floor", "min_dep", "min_mat"),
    [
        ("licensed_bank", LB_FLOOR, 0, 0),
        ("restricted_licence_bank", RLB_FLOOR, RLB_MIN_DEP, 0),
        ("deposit_taking_company", DTC_FLOOR, DTC_MIN_DEP, 3),
    ],
)
def test_cap155_sch7_tier_capital_and_deposit_cliffs(tier: str, floor: int, min_dep: int, min_mat: int) -> None:
    # Paid-up capital cliff: floor - 1 / floor / floor + 1
    for delta, want_ok, want_short in [(-1, False, 1), (0, True, 0), (1, True, 0)]:
        res = execute_tool(
            TOOL,
            _base(
                ai_tier=tier,
                paid_up_capital_cents=floor + delta,
                deposit_amount_cents=min_dep,
                deposit_maturity_months=min_mat,
            ),
        )
        assert res["capital_compliant"] is want_ok
        assert res["capital_shortfall_cents"] == want_short
        assert res["overall_compliant"] is want_ok

    # Deposit size cliff (RLB and DTC)
    if min_dep > 0:
        for delta, want_ok in [(-1, False), (0, True), (1, True)]:
            res = execute_tool(
                TOOL,
                _base(
                    ai_tier=tier,
                    paid_up_capital_cents=floor,
                    deposit_amount_cents=min_dep + delta,
                    deposit_maturity_months=min_mat,
                ),
            )
            assert res["deposit_size_compliant"] is want_ok
            assert res["overall_compliant"] is want_ok

    # Deposit maturity cliff (DTC: 2 / 3 / 4 months)
    if min_mat > 0:
        for months, want_ok in [(min_mat - 1, False), (min_mat, True), (min_mat + 1, True)]:
            res = execute_tool(
                TOOL,
                _base(
                    ai_tier=tier,
                    paid_up_capital_cents=floor,
                    deposit_amount_cents=min_dep,
                    deposit_maturity_months=months,
                ),
            )
            assert res["deposit_maturity_compliant"] is want_ok
            assert res["overall_compliant"] is want_ok


def test_cap155s_date_cutoffs_and_ascp_routing() -> None:
    t1 = 100_000_000_000  # HK$1B -> 5% = HK$50M (above both HK$10M and HK$20M)
    r_pre = execute_tool(
        TOOL,
        _base(
            assessment_date="2019-06-30",
            tier1_capital_cents=t1,
            single_connected_natural_person_exposure_cents=ASCP_2026 + 1,
        ),
    )
    assert r_pre["cap155s_in_force"] is False
    assert r_pre["connected_regime"] == "pre_cap155s"
    assert r_pre["exposure_limits_compliant"] is True

    r_2019 = execute_tool(
        TOOL,
        _base(
            assessment_date="2019-07-01",
            tier1_capital_cents=t1,
            single_connected_natural_person_exposure_cents=ASCP_PRE_2026 + 1,
        ),
    )
    assert r_2019["cap155s_in_force"] is True
    assert r_2019["ln152_2025_in_force"] is False
    assert r_2019["connected_regime"] == "cap155s_2019_ascp_10m"
    assert r_2019["ascp_limit_cents"] == ASCP_PRE_2026
    assert r_2019["ascp_compliant"] is False

    r_2025_end = execute_tool(
        TOOL,
        _base(
            assessment_date="2025-12-31",
            tier1_capital_cents=t1,
            single_connected_natural_person_exposure_cents=ASCP_PRE_2026,
        ),
    )
    assert r_2025_end["ln152_2025_in_force"] is False
    assert r_2025_end["ascp_compliant"] is True

    r_2026 = execute_tool(
        TOOL,
        _base(
            assessment_date="2026-01-01",
            tier1_capital_cents=t1,
            single_connected_natural_person_exposure_cents=ASCP_2026,
        ),
    )
    assert r_2026["ln152_2025_in_force"] is True
    assert r_2026["connected_regime"] == "cap155s_ln152_2025_ascp_20m"
    assert r_2026["ascp_limit_cents"] == ASCP_2026
    assert r_2026["ascp_compliant"] is True

    r_2026_over = execute_tool(
        TOOL,
        _base(
            assessment_date="2026-01-01",
            tier1_capital_cents=t1,
            single_connected_natural_person_exposure_cents=ASCP_2026 + 1,
        ),
    )
    assert r_2026_over["ascp_compliant"] is False
    assert r_2026_over["ascp_excess_cents"] == 1

    # Pre-2026 small Tier 1 (< HK$200M): r. 87(c) is flat HK$10M without the 5% Tier 1 limb,
    # while r. 87(b) ACNPE still enforces 5% of Tier 1.
    r_pre2026_small = execute_tool(
        TOOL,
        _base(
            assessment_date="2025-12-31",
            ai_tier="deposit_taking_company",
            paid_up_capital_cents=DTC_FLOOR,
            deposit_amount_cents=DTC_MIN_DEP,
            deposit_maturity_months=3,
            tier1_capital_cents=10_000_000_000,  # HK$100M -> 5% = HK$5M < HK$10M
            connected_parties_total_exposure_cents=600_000_000,
            connected_natural_persons_total_exposure_cents=600_000_000,
            single_connected_natural_person_exposure_cents=600_000_000,
        ),
    )
    assert r_pre2026_small["ln152_2025_in_force"] is False
    assert r_pre2026_small["acnpe_limit_cents"] == 500_000_000
    assert r_pre2026_small["ascp_limit_cents"] == ASCP_PRE_2026
    assert r_pre2026_small["ascp_compliant"] is True
    assert r_pre2026_small["ascp_excess_cents"] == 0
    assert r_pre2026_small["acnpe_compliant"] is False
    assert r_pre2026_small["overall_compliant"] is False


def test_cap155s_concentration_and_monotonicity_sweeps() -> None:
    t1 = 400_000_000_000  # HK$4B
    # Part 7 non-G-SIB vs G-SIB cliff
    for is_local, is_cp, lim_bps, lim in [
        (False, False, 2500, 100_000_000_000),
        (True, False, 2500, 100_000_000_000),
        (False, True, 2500, 100_000_000_000),
        (True, True, 1500, 60_000_000_000),
    ]:
        for delta, ok in [(-1, True), (0, True), (1, False)]:
            r = execute_tool(
                TOOL,
                _base(
                    tier1_capital_cents=t1,
                    is_local_gsib=is_local,
                    counterparty_is_gsib=is_cp,
                    single_counterparty_exposure_cents=lim + delta,
                ),
            )
            assert r["single_counterparty_limit_bps"] == lim_bps
            assert r["single_counterparty_limit_cents"] == lim
            assert r["single_counterparty_compliant"] is ok

    # Part 2 equity, Part 8 ACPE, Part 8 ACNPE cliffs
    for field, prefix, lim in [
        ("equity_exposure_cents", "equity", 100_000_000_000),
        ("connected_parties_total_exposure_cents", "acpe", 60_000_000_000),
        ("connected_natural_persons_total_exposure_cents", "acnpe", 20_000_000_000),
    ]:
        for delta, ok in [(-1, True), (0, True), (1, False)]:
            r = execute_tool(TOOL, _base(tier1_capital_cents=t1, **{field: lim + delta}))
            assert r[f"{prefix}_compliant"] is ok
            assert r[f"{prefix}_excess_cents"] == (0 if ok else 1)

    # Monotonicity under rising Tier 1 capital
    prev_excess = None
    for step_t1 in [100_000, 1_000_000, 100_000_000, 10_000_000_000]:
        r = execute_tool(
            TOOL,
            _base(
                tier1_capital_cents=step_t1,
                is_local_gsib=True,
                counterparty_is_gsib=True,
                single_counterparty_exposure_cents=5_000_000_000,
                equity_exposure_cents=5_000_000_000,
            ),
        )
        cur = r["single_counterparty_excess_cents"] + r["equity_excess_cents"]
        if prev_excess is not None:
            assert cur <= prev_excess
        prev_excess = cur


def test_cap155s_http_422_bad_inputs() -> None:
    bad_payloads: list[dict[str, Any]] = [
        {},
        {"assessment_date": "2026-1-1", "ai_tier": "licensed_bank"},
        {"assessment_date": " 2026-01-01", "ai_tier": "licensed_bank"},
        {"assessment_date": "1899-12-31", "ai_tier": "licensed_bank"},
        {"assessment_date": "2101-01-01", "ai_tier": "licensed_bank"},
        {"assessment_date": "2026-01-01", "ai_tier": "shadow_bank"},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "paid_up_capital_cents": -1},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "paid_up_capital_cents": MAX_AMOUNT_CENTS + 1},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "deposit_maturity_months": MAX_MONTHS + 1},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "paid_up_capital_cents": 1.5},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "is_local_gsib": "true"},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "unknown_field": 1},
        {"assessment_date": "2026-01-01", "ai_tier": "licensed_bank", "tier1_capital_cents": None},
    ]
    RATE_LIMITER.configure(limit_rpm=200)
    try:
        client = TestClient(app)
        for payload in bad_payloads:
            resp = client.post(f"/v1/eval/{TOOL}", json=payload)
            assert resp.status_code == 422, (payload, resp.status_code, resp.text)
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
