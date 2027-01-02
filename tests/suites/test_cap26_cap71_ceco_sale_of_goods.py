"""Unit, boundary-sweep, cross-field, conservation, and HTTP 422 tests for Cap. 71 & Cap. 26."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
VECTOR_FILE = REPO_ROOT / "vectors" / "suites" / "cap26_cap71_ceco_sale_of_goods.json"


def _run(payload: dict[str, Any]) -> dict[str, Any]:
    return execute_tool("hk_cap26_cap71_ceco_sogo_eval", payload)


def _base_ceco(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "mode": "exemption_clause_control",
        "governing_date": "2026-06-01",
        "claim_kind": "other_negligence_loss",
        "mechanism": "contract_term",
        "contract_category": "standard_goods_or_services",
        "buyer_is_business": True,
        "seller_is_business": True,
        "goods_ordinarily_private_use": False,
        "sale_by_auction_or_tender": False,
        "written_standard_terms": True,
        "international_supply_qualifies": False,
        "hk_law_only_by_choice": False,
        "foreign_choice_of_law": False,
        "claimed_loss_cents": 1000000,
    }
    base.update(overrides)
    return base


def _base_sogo(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "mode": "sogo_implied_terms_acceptance",
        "governing_date": "2026-06-01",
        "sogo_breach_kind": "s15_description",
        "seller_is_business": True,
        "defect_drawn_to_attention_pre_contract": False,
        "pre_contract_exam_would_reveal": False,
        "purpose_made_known_and_relied": False,
        "bulk_corresponds_with_sample": True,
        "latent_unmerchantable_sample_defect": False,
        "goods_delivered": True,
        "buyer_previously_examined": False,
        "reasonable_exam_opportunity_given": True,
        "express_intimation_of_acceptance": False,
        "act_inconsistent_with_ownership": False,
        "sub_sale_or_disposition_only": False,
        "days_retained_without_rejection": 5,
        "reasonable_time_days": 10,
    }
    base.update(overrides)
    return base


def test_all_vectors_pass_and_carry_provenance() -> None:
    doc = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
    vectors = doc["vectors"]
    assert len(vectors) >= 12
    seen_ids: set[str] = set()
    for vec in vectors:
        assert vec["id"] not in seen_ids
        seen_ids.add(vec["id"])
        assert vec["source_type"] == "clean_room_synthetic"
        res = _run(vec["input"])
        for k, v in vec["expect"].items():
            assert res[k] == v, f"{vec['id']} mismatch on {k}: got {res[k]!r}, expected {v!r}"
        assert res["fact_provenance"][0]["file"] == "facts/cap26_cap71_ceco_sale_of_goods.json"
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert len(res["lean_theorems"]) == 12


def test_cap71_commencement_date_boundary_sweep() -> None:
    for gov_dt, exp_in_force, exp_outcome in (
        ("1990-11-30", False, "not_controlled_pre_cap71"),
        ("1990-12-01", True, "void_absolute_bar"),
        ("1990-12-02", True, "void_absolute_bar"),
    ):
        res = _run(_base_ceco(governing_date=gov_dt, claim_kind="death_personal_injury_negligence"))
        assert res["cap71_in_force"] is exp_in_force
        assert res["clause_outcome"] == exp_outcome


def test_loss_cap_boundary_and_conservation_sweep() -> None:
    claimed = 10_000_000
    for cap, exp_rec, exp_excl in (
        (0, 0, claimed),
        (claimed - 1, claimed - 1, 1),
        (claimed, claimed, 0),
        (claimed + 1, claimed, 0),
        (None, 0, claimed),
    ):
        payload = _base_ceco(
            claim_kind="other_negligence_loss",
            claimed_loss_cents=claimed,
            reasonableness_satisfied=True,
        )
        if cap is not None:
            payload["liability_cap_cents"] = cap
        res = _run(payload)
        assert res["recoverable_loss_cents"] == exp_rec
        assert res["effective_exclusion_cents"] == exp_excl
        assert res["recoverable_loss_cents"] + res["effective_exclusion_cents"] == claimed


def test_sch1_exclusions_and_non_business_boundaries() -> None:
    # para. 1 excludes ss. 7, 8, 9, 12 (even death/PI under insurance), never s. 11
    for cat in (
        "insurance",
        "land_interest",
        "intellectual_property",
        "company_formation_constitution",
        "securities_transfer",
    ):
        r7 = _run(_base_ceco(claim_kind="death_personal_injury_negligence", contract_category=cat))
        assert r7["clause_outcome"] == "permitted_excluded_by_sch1"
        r11 = _run(_base_ceco(claim_kind="sogo_s14_title", contract_category=cat))
        assert r11["clause_outcome"] == "void_absolute_bar"

    # Maritime paras. 2-3 retain s. 7(1) and consumer protection, exclude non-consumer s. 7(2)/8/12
    for cat in ("marine_salvage_towage", "charterparty", "carriage_of_goods_by_ship_or_hovercraft"):
        r_pi = _run(_base_ceco(claim_kind="death_personal_injury_negligence", contract_category=cat))
        assert r_pi["clause_outcome"] == "void_absolute_bar"
        r_b2b = _run(_base_ceco(claim_kind="other_negligence_loss", contract_category=cat))
        assert r_b2b["clause_outcome"] == "permitted_excluded_by_sch1"
        r_cons = _run(
            _base_ceco(
                claim_kind="other_negligence_loss",
                contract_category=cat,
                buyer_is_business=False,
                goods_ordinarily_private_use=True,
                reasonableness_satisfied=False,
            )
        )
        assert r_cons["clause_outcome"] == "void_unreasonable"

    # Employment para. 4: protected in favour of employee, excluded against employer
    r_emp = _run(
        _base_ceco(
            claim_kind="death_personal_injury_negligence",
            contract_category="employment_contract",
            claimant_is_employee=True,
        )
    )
    assert r_emp["clause_outcome"] == "void_absolute_bar"
    r_empr = _run(
        _base_ceco(
            claim_kind="death_personal_injury_negligence",
            contract_category="employment_contract",
            claimant_is_employee=False,
        )
    )
    assert r_empr["clause_outcome"] == "permitted_excluded_by_sch1"

    # s. 2(2) non-business negligence is outside s. 7
    r_priv = _run(_base_ceco(claim_kind="death_personal_injury_negligence", seller_is_business=False))
    assert r_priv["clause_outcome"] == "permitted_outside_ceco_scope"


def test_s16_notice_guard_and_s17_decoupling() -> None:
    # s. 16(1) covers contract terms only, NOT notices
    r_notice = _run(
        _base_ceco(
            claim_kind="other_negligence_loss",
            mechanism="notice",
            international_supply_qualifies=True,
            reasonableness_satisfied=False,
        )
    )
    assert r_notice["clause_outcome"] == "void_unreasonable"

    # s. 17(2) foreign law without evasion or HK consumer steps -> outside CECO
    r_for = _run(
        _base_ceco(
            claim_kind="death_personal_injury_negligence",
            foreign_choice_of_law=True,
            foreign_choice_evades_ceco=False,
            hk_consumer_essential_steps_in_hk=False,
        )
    )
    assert r_for["clause_outcome"] == "permitted_outside_ceco_scope"

    # s. 17(2)(b) HK-resident consumer essential steps triggers CECO even without evasion
    r_hkc = _run(
        _base_ceco(
            claim_kind="sogo_s15_17_quality_desc_sample",
            buyer_is_business=False,
            goods_ordinarily_private_use=True,
            foreign_choice_of_law=True,
            foreign_choice_evades_ceco=False,
            hk_consumer_essential_steps_in_hk=True,
        )
    )
    assert r_hkc["clause_outcome"] == "void_consumer_protection"

    # s. 15(1) consumer arbitration: B2B or election enforceable; silent consumer barred
    for post_c, inv, exp_enf in (
        (False, False, False),
        (True, False, True),
        (False, True, True),
        (True, True, True),
    ):
        res = _run(
            {
                "mode": "consumer_arbitration_gate",
                "governing_date": "2026-06-01",
                "buyer_is_business": False,
                "seller_is_business": True,
                "goods_ordinarily_private_use": True,
                "sale_by_auction_or_tender": False,
                "foreign_choice_of_law": False,
                "post_dispute_written_consent": post_c,
                "consumer_invoked_arbitration": inv,
            }
        )
        assert res["arbitration_clause_enforceable"] is exp_enf


def test_sogo_acceptance_day_cliff_and_implied_terms() -> None:
    # Reasonable time cliff: reasonable_time_days - 1, exact, + 1
    for days, exp_acc, exp_rej in (
        (9, False, True),
        (10, False, True),
        (11, True, False),
    ):
        res = _run(_base_sogo(days_retained_without_rejection=days, reasonable_time_days=10))
        assert res["goods_accepted"] is exp_acc
        assert res["buyer_may_reject"] is exp_rej

    # s. 16(2) requires business seller and undisclosed/unrevealable defect
    assert _run(_base_sogo(sogo_breach_kind="s16_2_merchantable_quality", seller_is_business=False))["implied_term_breached"] is False
    assert _run(_base_sogo(sogo_breach_kind="s16_2_merchantable_quality", defect_drawn_to_attention_pre_contract=True))["implied_term_breached"] is False
    assert _run(_base_sogo(sogo_breach_kind="s16_2_merchantable_quality", pre_contract_exam_would_reveal=True))["implied_term_breached"] is False
    assert _run(_base_sogo(sogo_breach_kind="s16_2_merchantable_quality"))["implied_term_breached"] is True

    # Undelivered goods cannot trigger inconsistent-act or lapse acceptance
    r_undel = _run(
        _base_sogo(
            goods_delivered=False,
            act_inconsistent_with_ownership=True,
            days_retained_without_rejection=365,
            reasonable_time_days=7,
        )
    )
    assert r_undel["goods_accepted"] is False


def test_http_422_bad_inputs_and_200_smoke() -> None:
    client = TestClient(app)
    RATE_LIMITER.configure(limit_rpm=None)
    bad_cases: list[tuple[dict[str, Any], str]] = [
        # Unknown field
        (_base_ceco(unexpected_field=True), "unknown field"),
        # Cross-mode field (hk_law_only_by_choice not allowed in consumer_arbitration_gate!)
        (
            {
                "mode": "consumer_arbitration_gate",
                "governing_date": "2026-06-01",
                "buyer_is_business": False,
                "seller_is_business": True,
                "goods_ordinarily_private_use": True,
                "sale_by_auction_or_tender": False,
                "foreign_choice_of_law": False,
                "hk_law_only_by_choice": True,
                "post_dispute_written_consent": False,
                "consumer_invoked_arbitration": False,
            },
            "not allowed for mode",
        ),
        # Mutually exclusive choice-of-law flags
        (_base_ceco(hk_law_only_by_choice=True, foreign_choice_of_law=True), "cannot both be true"),
        # Sub-flags without foreign_choice_of_law
        (_base_ceco(foreign_choice_evades_ceco=True), "require foreign_choice_of_law=true"),
        # Missing claimant_is_employee for employment_contract
        (_base_ceco(contract_category="employment_contract"), "claimant_is_employee is required"),
        # claimant_is_employee on non-employment contract
        (_base_ceco(claimant_is_employee=True), "only valid for contract_category='employment_contract'"),
        # Out-of-range sch2_factors_met_count
        (_base_ceco(sch2_factors_met_count=6), "between 0 and 5"),
        # Zero reasonable_time_days
        (_base_sogo(reasonable_time_days=0), "between 1 and 36500"),
        # Negative claimed_loss_cents
        (_base_ceco(claimed_loss_cents=-1), "out of range|non-negative|between"),
        # Non-canonical ISO date with whitespace
        (_base_ceco(governing_date=" 2026-06-01"), "canonical yyyy-mm-dd"),
        # Year out of 1900..2100
        (_base_ceco(governing_date="1899-12-31"), "1900..2100"),
    ]
    try:
        for payload, pat in bad_cases:
            resp = client.post("/v1/eval/hk_cap26_cap71_ceco_sogo_eval", json=payload)
            assert resp.status_code == 422, f"Expected 422 for {payload}, got {resp.status_code}: {resp.text}"
            assert any(p.lower() in resp.text.lower() for p in pat.split("|")), (
                f"Expected error matching {pat!r} for {payload}, got {resp.text}"
            )

        # Invalid calendar date: accept Python 3.12+ wording
        resp_cal = client.post(
            "/v1/eval/hk_cap26_cap71_ceco_sogo_eval",
            json=_base_ceco(governing_date="2025-02-29"),
        )
        assert resp_cal.status_code == 422
        body_lower = resp_cal.text.lower()
        assert ("day is out of range" in body_lower) or ("range 1.." in body_lower)

        # Valid HTTP 200 smoke test
        ok_resp = client.post(
            "/v1/eval/hk_cap26_cap71_ceco_sogo_eval",
            json=_base_ceco(claim_kind="death_personal_injury_negligence"),
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["clause_outcome"] == "void_absolute_bar"
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
