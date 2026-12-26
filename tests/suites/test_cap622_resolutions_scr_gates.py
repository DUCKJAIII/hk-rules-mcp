"""Unit, boundary-sweep, monotonicity, and HTTP 422 tests for Cap. 622 Parts 9 & 12 Resolutions & SCR."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap622_resolutions_scr_gates.json"


def _run(payload: dict[str, Any]) -> dict[str, Any]:
    return execute_tool("hk_cap622_resolutions_scr_eval", payload)


def test_all_vectors_pass_and_carry_fact_provenance() -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    assert len(doc["vectors"]) >= 8
    for vec in doc["vectors"]:
        assert vec["source_type"] == "clean_room_synthetic"
        res = _run(vec["input"])
        for k, v in vec["expect"].items():
            assert res[k] == v, f"{vec['id']} mismatch on {k}: got {res[k]!r}, expected {v!r}"
        assert res["fact_provenance"][0]["file"] == "facts/cap622_resolutions_scr_gates.json"
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert len(res["lean_theorems"]) == 10


def test_ordinary_and_special_majority_boundary_sweeps() -> None:
    # Ordinary resolution: strictly > 50% (exact integer cross-multiplication, no bps rounding trap)
    for vf, va, exp_pass in (
        (4999, 5001, False),
        (5000, 5000, False),
        (5001, 4999, True),
        (10001, 10000, True),  # floor bps = 5000, but 2*10001 > 20001 -> True
    ):
        res = _run(
            {
                "mode": "ordinary_resolution",
                "governing_date": "2026-04-10",
                "notice_days_given": 14,
                "votes_for": vf,
                "votes_against": va,
            }
        )
        assert res["resolution_passed"] is exp_pass

    # Special resolution: >= 75% + s. 564(4) notice intent
    for vf, va, spec, exp_pass in (
        (7499, 2501, True, False),
        (7500, 2500, True, True),
        (7501, 2499, True, True),
        (10000, 0, False, False),
    ):
        res = _run(
            {
                "mode": "special_resolution",
                "governing_date": "2026-04-10",
                "notice_days_given": 14,
                "votes_for": vf,
                "votes_against": va,
                "special_resolution_notice_specified": spec,
            }
        )
        assert res["resolution_passed"] is exp_pass


def test_notice_short_notice_and_special_notice_sweeps() -> None:
    # Statutory minimum notice days: AGM 21, GM limited 14, GM unlimited 7
    for mt, min_d in (("agm", 21), ("gm_limited", 14), ("gm_unlimited", 7)):
        r_below = _run(
            {
                "mode": "meeting_notice",
                "governing_date": "2026-05-01",
                "meeting_type": mt,
                "notice_days_given": min_d - 1,
            }
        )
        assert r_below["is_short_notice"] is True
        assert r_below["notice_ok"] is False

        r_exact = _run(
            {
                "mode": "meeting_notice",
                "governing_date": "2026-05-01",
                "meeting_type": mt,
                "notice_days_given": min_d,
            }
        )
        assert r_exact["is_short_notice"] is False
        assert r_exact["notice_ok"] is True

    # Articles longer notice period overrides statutory floor (s. 571(2))
    r_art = _run(
        {
            "mode": "meeting_notice",
            "governing_date": "2026-05-01",
            "meeting_type": "gm_limited",
            "articles_notice_days": 28,
            "notice_days_given": 27,
        }
    )
    assert r_art["required_notice_days"] == 28
    assert r_art["is_short_notice"] is True

    # GM short notice requires BOTH majority in number AND >= 95% voting rights
    r_votes_only = _run(
        {
            "mode": "meeting_notice",
            "governing_date": "2026-05-01",
            "meeting_type": "gm_limited",
            "notice_days_given": 5,
            "total_members": 3,
            "consenting_members": 1,
            "total_voting_rights": 10000,
            "consenting_voting_rights": 9900,
        }
    )
    assert r_votes_only["short_notice_consent_ok"] is False

    for con_v, exp in ((9499, False), (9500, True), (9501, True)):
        r = _run(
            {
                "mode": "meeting_notice",
                "governing_date": "2026-05-01",
                "meeting_type": "gm_limited",
                "notice_days_given": 5,
                "total_members": 3,
                "consenting_members": 2,
                "total_voting_rights": 10000,
                "consenting_voting_rights": con_v,
            }
        )
        assert r["short_notice_consent_ok"] is exp

    # s. 578(1)-(3) special notice: 28d company + simultaneous (s. 578(2)) or >=14d separate (s. 578(3))
    for co_d, mem_d, exp in ((27, 14, False), (28, 0, False), (28, 13, False), (28, 14, True), (29, 15, True)):
        r = _run(
            {
                "mode": "meeting_notice",
                "governing_date": "2026-05-01",
                "meeting_type": "gm_limited",
                "notice_days_given": 14,
                "requires_special_notice": True,
                "special_notice_with_meeting_notice": False,
                "special_notice_to_company_days": co_d,
                "special_notice_to_members_days": mem_d,
            }
        )
        assert r["special_notice_ok"] is exp

    for co_d, exp in ((27, False), (28, True)):
        r_sim = _run(
            {
                "mode": "meeting_notice",
                "governing_date": "2026-05-01",
                "meeting_type": "gm_unlimited",
                "notice_days_given": 7,
                "requires_special_notice": True,
                "special_notice_with_meeting_notice": True,
                "special_notice_to_company_days": co_d,
                "special_notice_to_members_days": 0,
            }
        )
        assert r_sim["special_notice_ok"] is exp
        assert r_sim["all_gates_passed"] is exp


def test_written_resolution_and_s622_filing_sweeps() -> None:
    circ = dt.date(2026, 6, 1)
    for offset, exp_within in ((0, True), (26, True), (27, True), (28, False)):
        pd = (circ + dt.timedelta(days=offset)).isoformat()
        res = _run(
            {
                "mode": "written_resolution",
                "governing_date": pd,
                "circulation_date": circ.isoformat(),
                "passed_date": pd,
                "eligible_members_total": 3,
                "eligible_members_agreed": 3,
            }
        )
        assert res["written_resolution_within_period"] is exp_within
        assert res["resolution_passed"] is exp_within

    # Non-unanimous written resolution fails
    r_non_unan = _run(
        {
            "mode": "written_resolution",
            "governing_date": "2026-06-10",
            "circulation_date": "2026-06-01",
            "passed_date": "2026-06-10",
            "eligible_members_total": 3,
            "eligible_members_agreed": 2,
        }
    )
    assert r_non_unan["resolution_passed"] is False

    # Special resolution s. 622 15-day filing sweep + fine monotonicity
    passed = dt.date(2026, 5, 1)
    fines = []
    for delta in (14, 15, 16, 17, 18):
        fd = (passed + dt.timedelta(days=delta)).isoformat()
        res = _run(
            {
                "mode": "special_resolution",
                "governing_date": passed.isoformat(),
                "notice_days_given": 14,
                "votes_for": 80,
                "votes_against": 20,
                "passed_date": passed.isoformat(),
                "sr_filing_date": fd,
            }
        )
        assert res["sr_filing_ok"] is (delta <= 15)
        fines.append(res["sr_max_fine_cents"])
    assert fines == [0, 0, 1_030_000, 1_060_000, 1_090_000]


def test_scr_commencement_exemption_25pct_and_windows() -> None:
    # Pre-commencement (before 2018-03-01)
    r_pre = _run({"mode": "scr_gate", "governing_date": "2018-02-28"})
    assert r_pre["scr_regime_active"] is False
    assert r_pre["scr_required"] is False

    # Commencement day 2018-03-01
    r_comm = _run({"mode": "scr_gate", "governing_date": "2018-03-01"})
    assert r_comm["scr_regime_active"] is True
    assert r_comm["scr_required"] is True

    # Listed company exemption
    r_listed = _run({"mode": "scr_gate", "governing_date": "2026-03-01", "is_listed_company": True})
    assert r_listed["scr_required"] is False
    assert r_listed["all_gates_passed"] is True

    # >25% strict boundary on shares and voting rights
    for held, exp in ((2499, False), (2500, False), (2501, True)):
        r = _run(
            {
                "mode": "scr_gate",
                "governing_date": "2026-03-01",
                "shares_held": held,
                "total_shares": 10000,
            }
        )
        assert r["is_significant_controller"] is exp

    # 7-day entry window sweep + Level 4 + HK$700/day monotonicity
    trig = dt.date(2026, 3, 1)
    fines = []
    for delta in (6, 7, 8, 9):
        r = _run(
            {
                "mode": "scr_gate",
                "governing_date": "2026-03-10",
                "scr_trigger_date": trig.isoformat(),
                "scr_entry_date": (trig + dt.timedelta(days=delta)).isoformat(),
            }
        )
        assert r["scr_entry_ok"] is (delta <= 7)
        fines.append(r["scr_max_fine_cents"])
    assert fines == [0, 0, 2_570_000, 2_640_000]

    # Addressee s. 653ZA: flat Level 4 HK$25,000 (no daily default fine)
    r_addr = _run(
        {
            "mode": "scr_gate",
            "governing_date": "2026-04-01",
            "scr_notice_date": "2026-01-31",
            "scr_response_date": "2026-03-01",
            "scr_notice_type": "addressee_s653za",
        }
    )
    assert r_addr["scr_response_deadline"] == "2026-02-28"
    assert r_addr["scr_response_ok"] is False
    assert r_addr["scr_default_days"] == 0
    assert r_addr["scr_max_fine_cents"] == 2_500_000
    assert r_addr["all_gates_passed"] is False

    # Addressee s. 653ZA explicit default_days > 0 must fail all_gates_passed and report HK$25,000 Level 4
    r_addr_def = _run(
        {
            "mode": "scr_gate",
            "governing_date": "2026-04-01",
            "scr_notice_type": "addressee_s653za",
            "scr_default_days": 5,
        }
    )
    assert r_addr_def["all_gates_passed"] is False
    assert r_addr_def["scr_default_days"] == 0
    assert r_addr_def["scr_max_fine_cents"] == 2_500_000

    # Addressee s. 653ZA compliant -> all_gates_passed True, fine 0
    r_addr_ok = _run(
        {
            "mode": "scr_gate",
            "governing_date": "2026-02-28",
            "scr_notice_date": "2026-01-31",
            "scr_response_date": "2026-02-28",
            "scr_notice_type": "addressee_s653za",
        }
    )
    assert r_addr_ok["all_gates_passed"] is True
    assert r_addr_ok["scr_max_fine_cents"] == 0

    # Reversed SCR dates emit explicit chronology warnings without bogus overdue fines
    r_rev = _run(
        {
            "mode": "scr_gate",
            "governing_date": "2026-03-10",
            "scr_trigger_date": "2026-03-10",
            "scr_entry_date": "2026-03-09",
            "scr_notice_date": "2026-03-08",
            "scr_response_date": "2026-03-07",
        }
    )
    assert r_rev["all_gates_passed"] is False
    assert r_rev["scr_default_days"] == 0
    assert r_rev["scr_max_fine_cents"] == 0
    assert "scr_entry_date precedes scr_trigger_date." in r_rev["stale_weight_warning"]
    assert "scr_notice_date precedes scr_trigger_date." in r_rev["stale_weight_warning"]
    assert "scr_response_date precedes scr_notice_date." in r_rev["stale_weight_warning"]

    # Reversed written resolution dates emit explicit chronology warnings
    r_wr_rev = _run(
        {
            "mode": "written_resolution",
            "governing_date": "2026-06-10",
            "circulation_date": "2026-06-10",
            "passed_date": "2026-06-09",
            "post_passage_notice_date": "2026-06-08",
            "eligible_members_total": 2,
            "eligible_members_agreed": 2,
        }
    )
    assert r_wr_rev["all_gates_passed"] is False
    assert "passed_date precedes circulation_date." in r_wr_rev["stale_weight_warning"]
    assert "post_passage_notice_date precedes passed_date." in r_wr_rev["stale_weight_warning"]

    # Leap-year month-end clamping: 2024-01-31 + 1m = 2024-02-29
    r_leap = _run(
        {
            "mode": "scr_gate",
            "governing_date": "2024-02-29",
            "scr_notice_date": "2024-01-31",
            "scr_response_date": "2024-02-29",
        }
    )
    assert r_leap["scr_response_deadline"] == "2024-02-29"
    assert r_leap["scr_response_ok"] is True


def test_http_422_bad_inputs() -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    try:
        client = TestClient(app)
        bad_payloads = [
            {"mode": "invalid_mode", "governing_date": "2026-04-01"},
            {"mode": "ordinary_resolution", "governing_date": "2014-03-02"},
            {"mode": "written_resolution", "governing_date": "2026-04-01"},  # missing circulation_date
            {
                "mode": "meeting_notice",
                "governing_date": "2026-04-01",
                "total_members": 2,
                "consenting_members": 3,
            },
            {
                "mode": "scr_gate",
                "governing_date": "2026-04-01",
                "shares_held": 500,
                "total_shares": 100,
            },
            {"mode": "scr_gate", "governing_date": "2026-04-01", "unknown_field": 1},
            {"mode": "scr_gate", "governing_date": " 2026-04-01"},
            {"mode": "scr_gate", "governing_date": "2026-04-01 "},
            {"mode": "scr_gate", "governing_date": "2026-4-1"},
            {"mode": "written_resolution", "governing_date": "2026-04-01", "circulation_date": " 2026-03-20"},
        ]
        for payload in bad_payloads:
            resp = client.post("/v1/eval/hk_cap622_resolutions_scr_eval", json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload!r}, got {resp.status_code}: {resp.text}"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
