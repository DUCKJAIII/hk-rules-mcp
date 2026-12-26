"""Unit, boundary-sweep, monotonicity, HTTP 422, and pin-integrity tests for Cap. 26 & Cap. 71 (#413)."""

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
from hk_rules_mcp.rules.cap26_cap71_ceco_sale_of_goods import (  # noqa: E402
    FACT_FILE,
    LEAN_THEOREMS,
    MAX_AMOUNT_CENTS,
    MAX_DAYS,
    MAX_SCH2_FACTORS,
    RULE_ID,
    STATUTORY_CUTOFFS,
)

TOOL = "hk_cap26_cap71_ceco_sale_of_goods_eval"


def _base(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "contract_date": "2026-06-01",
        "liability_category": "sogo_s16_quality_fitness",
        "party_role": "consumer",
        "is_written_standard_terms": False,
        "is_goods_supply_contract": True,
        "is_non_contractual_notice": False,
        "parties_different_states": False,
        "has_cross_border_carriage_or_offer_delivery": False,
        "proper_law_is_hk_only_by_choice": False,
        "foreign_law_clause_selected": False,
        "foreign_law_evasion_or_hk_consumer": False,
        "schedule1_category": "none",
        "reasonableness_test_satisfied": False,
        "post_dispute_written_consent": False,
        "sch2_factors_met_count": 0,
        "seller_in_course_of_business": True,
        "defect_drawn_to_attention_or_examined": False,
        "buyer_intimated_acceptance": False,
        "buyer_inconsistent_act": False,
        "days_retained_after_delivery": 0,
        "reasonable_inspection_days": 14,
        "had_reasonable_opportunity_to_examine": True,
        "claim_amount_cents": 10_000_000,
        "proposed_liability_cap_cents": 2_000_000,
    }
    payload.update(overrides)
    return payload


def test_cap26_cap71_fact_pin_and_zero_dead_keys() -> None:
    fact_path = REPO_ROOT / FACT_FILE
    pin_path = REPO_ROOT / "facts" / "pins" / "cap26_cap71_ceco_sale_of_goods.json"
    raw = fact_path.read_bytes()
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    facts = json.loads(raw.decode("utf-8"))
    assert pin["sha256"] == hashlib.sha256(raw).hexdigest()
    assert pin["bytes"] == len(raw)
    assert pin["authority_class"] == "hksar_statute"
    assert pin["content_kind"] == "clean_room_parameters"
    assert pin["upstream_url"] == "https://www.elegislation.gov.hk/hk/cap71"
    assert STATUTORY_CUTOFFS["cap71_ceco_commencement"] == "1990-12-01"
    assert "covered_until" not in facts
    assert "coverage_kind" not in facts

    # Confirm zero dead non-metadata keys in facts JSON.
    py_src = (REPO_ROOT / "hk_rules_mcp" / "rules" / "cap26_cap71_ceco_sale_of_goods.py").read_text(
        encoding="utf-8"
    )
    metadata_keys = {
        "dataset_id",
        "ordinance",
        "source_provider",
        "upstream_url",
        "secondary_upstream_url",
        "retrieved_date",
    }
    for key in facts:
        if key not in metadata_keys:
            assert f'"{key}"' in py_src, f"Dead facts key: {key}"


def test_cap26_cap71_vectors_all_pass() -> None:
    vec_doc = json.loads(
        (REPO_ROOT / "vectors" / "suites" / "cap26_cap71_ceco_sale_of_goods.json").read_text(encoding="utf-8")
    )
    assert len(vec_doc["vectors"]) >= 12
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
    ("contract_date", "want_in_force", "want_outcome"),
    [
        ("1990-11-30", False, "pre_commencement_common_law"),
        ("1990-12-01", True, "void_absolute"),
        ("1990-12-02", True, "void_absolute"),
    ],
)
def test_cap71_commencement_cutoff_sweep(contract_date: str, want_in_force: bool, want_outcome: str) -> None:
    res = execute_tool(
        TOOL,
        _base(
            contract_date=contract_date,
            liability_category="death_personal_injury_negligence",
            party_role="consumer",
        ),
    )
    assert res["cap71_in_force"] is want_in_force
    assert res["exemption_outcome"] == want_outcome


@pytest.mark.parametrize("delta", [-1, 0, 1])
def test_cap26_s37_lapse_of_time_threshold_sweep(delta: int) -> None:
    window = 14
    res = execute_tool(
        TOOL,
        _base(
            days_retained_after_delivery=window + delta,
            reasonable_inspection_days=window,
            had_reasonable_opportunity_to_examine=True,
        ),
    )
    expected_lapse = delta >= 0
    assert res["s37_lapse_of_time_met"] is expected_lapse
    assert res["s37_deemed_accepted"] is expected_lapse
    assert res["buyer_may_reject_goods"] is (not expected_lapse)
    assert res["remedy_mode"] == ("damages_only_warranty" if expected_lapse else "reject_and_damages")


def test_cap71_schedule1_scope_and_marine_consumer_carveout() -> None:
    # Insurance excludes s. 8 breach, NOT s. 11 title, NOT s. 15 arbitration.
    r_s8 = execute_tool(
        TOOL,
        _base(liability_category="contract_breach_term", schedule1_category="insurance"),
    )
    assert r_s8["schedule1_applies_to_section"] is True
    assert r_s8["exemption_outcome"] == "exempt_schedule1"

    r_s11 = execute_tool(
        TOOL,
        _base(liability_category="sogo_s14_title", schedule1_category="insurance"),
    )
    assert r_s11["schedule1_applies_to_section"] is False
    assert r_s11["exemption_outcome"] == "void_absolute"

    r_s15 = execute_tool(
        TOOL,
        _base(liability_category="consumer_arbitration_predispute", schedule1_category="land_interest"),
    )
    assert r_s15["schedule1_applies_to_section"] is False
    assert r_s15["exemption_outcome"] == "void_consumer"

    # Marine salvage/charterparty preserves consumers and s. 7(1) death/PI.
    r_mar_cons = execute_tool(
        TOOL,
        _base(
            liability_category="other_negligence_loss",
            party_role="consumer",
            schedule1_category="marine_salvage_towage_charterparty",
        ),
    )
    assert r_mar_cons["schedule1_applies_to_section"] is False
    assert r_mar_cons["exemption_outcome"] == "void_unreasonable"

    r_mar_b2b = execute_tool(
        TOOL,
        _base(
            liability_category="other_negligence_loss",
            party_role="b2b_non_consumer",
            schedule1_category="marine_salvage_towage_charterparty",
        ),
    )
    assert r_mar_b2b["schedule1_applies_to_section"] is True
    assert r_mar_b2b["exemption_outcome"] == "exempt_schedule1"


def test_cap71_s16_notice_and_s17_choice_of_law_edges() -> None:
    # Non-contractual notice is never exempted by s. 16.
    r_notice = execute_tool(
        TOOL,
        _base(
            liability_category="other_negligence_loss",
            party_role="b2b_non_consumer",
            parties_different_states=True,
            has_cross_border_carriage_or_offer_delivery=True,
            is_non_contractual_notice=True,
        ),
    )
    assert r_notice["is_international_supply_contract"] is True
    assert r_notice["s16_exempt_applies"] is False
    assert r_notice["exemption_outcome"] == "void_unreasonable"

    # s. 17(1) disapplies ss. 7-12 only when HK law applies solely by choice.
    r_s17_1 = execute_tool(
        TOOL,
        _base(
            proper_law_is_hk_only_by_choice=True,
            foreign_law_clause_selected=False,
            foreign_law_evasion_or_hk_consumer=False,
        ),
    )
    assert r_s17_1["s17_1_hk_choice_disapplies_ss7_to_12"] is True
    assert r_s17_1["exemption_outcome"] == "exempt_s17_1_hk_choice"

    # s. 17(1) MUST NOT disapply s. 15 consumer pre-dispute arbitration.
    r_s17_1_s15 = execute_tool(
        TOOL,
        _base(
            liability_category="consumer_arbitration_predispute",
            party_role="consumer",
            proper_law_is_hk_only_by_choice=True,
            foreign_law_clause_selected=False,
            post_dispute_written_consent=False,
        ),
    )
    assert r_s17_1_s15["s17_1_hk_choice_disapplies_ss7_to_12"] is False
    assert r_s17_1_s15["cap71_applies"] is True
    assert r_s17_1_s15["exemption_outcome"] == "void_consumer"
    assert r_s17_1_s15["controlling_section"] == "Cap. 71 s. 15"

    # s. 17(2) does NOT fire on domestic HK contracts with no foreign governing-law clause.
    r_dom = execute_tool(
        TOOL,
        _base(
            foreign_law_clause_selected=False,
            foreign_law_evasion_or_hk_consumer=True,
        ),
    )
    assert r_dom["s17_anti_evasion_triggered"] is False
    assert r_dom["s17_1_hk_choice_disapplies_ss7_to_12"] is False
    assert r_dom["exemption_outcome"] == "void_consumer"

    # s. 17(2) fires when foreign governing-law clause is selected with evasion or HK consumer.
    r_s17_2 = execute_tool(
        TOOL,
        _base(
            foreign_law_clause_selected=True,
            foreign_law_evasion_or_hk_consumer=True,
        ),
    )
    assert r_s17_2["s17_anti_evasion_triggered"] is True
    assert r_s17_2["s17_1_hk_choice_disapplies_ss7_to_12"] is False
    assert r_s17_2["exemption_outcome"] == "void_consumer"


def test_cap26_no_sogo_implied_term_coherent_receipts() -> None:
    r_non_goods = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s14_title",
            party_role="b2b_non_consumer",
            is_goods_supply_contract=False,
        ),
    )
    assert r_non_goods["sogo_implied_term_applies"] is False
    assert r_non_goods["exemption_outcome"] == "no_sogo_implied_term"
    assert r_non_goods["exemption_held_void"] is False
    assert r_non_goods["exemption_effective"] is False
    assert r_non_goods["capped_liability_cents"] == 0
    assert r_non_goods["effective_exclusion_cents"] == 0
    assert r_non_goods["controlling_section"] == "Not Cap. 26 sale of goods"

    r_proviso = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s16_quality_fitness",
            party_role="consumer",
            defect_drawn_to_attention_or_examined=True,
        ),
    )
    assert r_proviso["sogo_implied_term_applies"] is False
    assert r_proviso["exemption_outcome"] == "no_sogo_implied_term"
    assert r_proviso["exemption_held_void"] is False
    assert r_proviso["exemption_effective"] is False
    assert r_proviso["capped_liability_cents"] == 0
    assert r_proviso["effective_exclusion_cents"] == 0
    assert r_proviso["controlling_section"] == "Cap. 26 s. 16(2) proviso"

    r_non_biz = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s16_quality_fitness",
            party_role="consumer",
            seller_in_course_of_business=False,
        ),
    )
    assert r_non_biz["sogo_implied_term_applies"] is False
    assert r_non_biz["exemption_outcome"] == "no_sogo_implied_term"
    assert r_non_biz["controlling_section"] == "Cap. 26 s. 16(2) (non-business seller)"


def test_cap71_review_v2_edges_and_zero_inspection_window() -> None:
    # 1. s. 17(1) does NOT exempt non-contractual notice (incl. death/PI).
    r_notice_s17 = execute_tool(
        TOOL,
        _base(
            liability_category="death_personal_injury_negligence",
            party_role="consumer",
            proper_law_is_hk_only_by_choice=True,
            is_non_contractual_notice=True,
        ),
    )
    assert r_notice_s17["s17_1_hk_choice_disapplies_ss7_to_12"] is False
    assert r_notice_s17["exemption_outcome"] == "void_absolute"

    # 2. Non-evasive foreign governing-law clause displaces Cap. 71 explicitly.
    r_foreign_ok = execute_tool(
        TOOL,
        _base(
            liability_category="contract_breach_term",
            party_role="b2b_non_consumer",
            is_written_standard_terms=True,
            foreign_law_clause_selected=True,
            foreign_law_evasion_or_hk_consumer=False,
            claim_amount_cents=30_000_000,
            proposed_liability_cap_cents=5_000_000,
        ),
    )
    assert r_foreign_ok["s17_2_foreign_law_exempt"] is True
    assert r_foreign_ok["cap71_applies"] is False
    assert r_foreign_ok["exemption_outcome"] == "exempt_foreign_law"
    assert r_foreign_ok["capped_liability_cents"] == 5_000_000

    # Non-contractual notice is never exempted by s. 17(2) foreign law clause either.
    r_notice_s17_2 = execute_tool(
        TOOL,
        _base(
            liability_category="other_negligence_loss",
            party_role="b2b_non_consumer",
            foreign_law_clause_selected=True,
            foreign_law_evasion_or_hk_consumer=False,
            is_non_contractual_notice=True,
        ),
    )
    assert r_notice_s17_2["s17_2_foreign_law_exempt"] is False
    assert r_notice_s17_2["exemption_outcome"] == "void_unreasonable"

    # 3. private_non_business + business seller triggers s. 11(3) reasonableness.
    for reas, want in [(False, "void_unreasonable"), (True, "enforceable_reasonable")]:
        r_priv = execute_tool(
            TOOL,
            _base(
                liability_category="sogo_s15_description",
                party_role="private_non_business",
                seller_in_course_of_business=True,
                reasonableness_test_satisfied=reas,
            ),
        )
        assert r_priv["exemption_outcome"] == want
        assert r_priv["reasonableness_required"] is True
        assert r_priv["controlling_section"] == "Cap. 71 s. 11(3) / Cap. 26 s. 15"

    # 4. Non-goods contract zeroes s. 37 flags even when retained/intimated/inconsistent.
    r_ng = execute_tool(
        TOOL,
        _base(
            liability_category="contract_breach_term",
            is_goods_supply_contract=False,
            buyer_intimated_acceptance=True,
            buyer_inconsistent_act=True,
            days_retained_after_delivery=100,
            reasonable_inspection_days=14,
            had_reasonable_opportunity_to_examine=True,
        ),
    )
    assert r_ng["s37_lapse_of_time_met"] is False
    assert r_ng["s37_deemed_accepted"] is False

    # 5. Schedule 1 does NOT exempt non-contractual notices.
    r_sch1_notice = execute_tool(
        TOOL,
        _base(
            liability_category="other_negligence_loss",
            party_role="b2b_non_consumer",
            schedule1_category="land_interest",
            is_non_contractual_notice=True,
        ),
    )
    assert r_sch1_notice["schedule1_applies_to_section"] is False
    assert r_sch1_notice["exemption_outcome"] == "void_unreasonable"

    # 6. s. 11(4): private_non_business + non-business seller routes s. 15/17 through s. 11(3).
    for reas, want in [(False, "void_unreasonable"), (True, "enforceable_reasonable")]:
        r_priv_nb = execute_tool(
            TOOL,
            _base(
                liability_category="sogo_s17_sample",
                party_role="private_non_business",
                seller_in_course_of_business=False,
                reasonableness_test_satisfied=reas,
            ),
        )
        assert r_priv_nb["exemption_outcome"] == want
        assert r_priv_nb["reasonableness_required"] is True
        assert r_priv_nb["controlling_section"] == "Cap. 71 s. 11(3) / Cap. 26 s. 17"

    # 7. Effective total exclusion (capped_liability_cents=0) blocks rejection coherently; partial cap keeps rejection.
    r_tot_excl = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s15_description",
            party_role="b2b_non_consumer",
            reasonableness_test_satisfied=True,
            claim_amount_cents=15_000_000,
            proposed_liability_cap_cents=0,
        ),
    )
    assert r_tot_excl["exemption_effective"] is True
    assert r_tot_excl["capped_liability_cents"] == 0
    assert r_tot_excl["buyer_may_reject_goods"] is False
    assert r_tot_excl["remedy_mode"] == "excluded_by_effective_term"

    r_part_cap = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s15_description",
            party_role="b2b_non_consumer",
            reasonableness_test_satisfied=True,
            claim_amount_cents=15_000_000,
            proposed_liability_cap_cents=5_000_000,
        ),
    )
    assert r_part_cap["exemption_effective"] is True
    assert r_part_cap["capped_liability_cents"] == 5_000_000
    assert r_part_cap["effective_exclusion_cents"] == 10_000_000
    assert r_part_cap["buyer_may_reject_goods"] is True
    assert r_part_cap["remedy_mode"] == "reject_with_capped_damages"

    # Defect A guard: claim_amount_cents=0 with non-zero proposed cap is NOT a total exclusion.
    r_zero_claim_nonzero_cap = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s15_description",
            party_role="b2b_non_consumer",
            reasonableness_test_satisfied=True,
            claim_amount_cents=0,
            proposed_liability_cap_cents=5_000_000,
        ),
    )
    assert r_zero_claim_nonzero_cap["exemption_effective"] is True
    assert r_zero_claim_nonzero_cap["capped_liability_cents"] == 0
    assert r_zero_claim_nonzero_cap["effective_exclusion_cents"] == 0
    assert r_zero_claim_nonzero_cap["buyer_may_reject_goods"] is True
    assert r_zero_claim_nonzero_cap["remedy_mode"] == "reject_with_capped_damages"

    # 8. s. 17(2) anti-evasion does not trigger on non-contractual notices.
    r_evasion_notice = execute_tool(
        TOOL,
        _base(
            liability_category="other_negligence_loss",
            party_role="consumer",
            foreign_law_clause_selected=True,
            foreign_law_evasion_or_hk_consumer=True,
            is_non_contractual_notice=True,
        ),
    )
    assert r_evasion_notice["s17_anti_evasion_triggered"] is False
    assert r_evasion_notice["s17_2_foreign_law_exempt"] is False
    assert r_evasion_notice["exemption_outcome"] == "void_unreasonable"

    # 9. Omitted proposed_liability_cap_cents (None) does NOT trigger excluded_by_effective_term.
    r_uncapped = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s15_description",
            party_role="b2b_non_consumer",
            reasonableness_test_satisfied=True,
            claim_amount_cents=15_000_000,
            proposed_liability_cap_cents=None,
        ),
    )
    assert r_uncapped["proposed_liability_cap_cents"] is None
    assert r_uncapped["capped_liability_cents"] == 15_000_000
    assert r_uncapped["effective_exclusion_cents"] == 0
    assert r_uncapped["buyer_may_reject_goods"] is True
    assert r_uncapped["remedy_mode"] == "reject_and_damages"

    # 10. no_sogo_implied_term takes priority BEFORE s. 16 international supply exemption.
    r_no_sogo_intl = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s16_quality_fitness",
            party_role="b2b_non_consumer",
            defect_drawn_to_attention_or_examined=True,
            parties_different_states=True,
            has_cross_border_carriage_or_offer_delivery=True,
            claim_amount_cents=20_000_000,
            proposed_liability_cap_cents=5_000_000,
        ),
    )
    assert r_no_sogo_intl["cap71_applies"] is False
    assert r_no_sogo_intl["exemption_outcome"] == "no_sogo_implied_term"
    assert r_no_sogo_intl["exemption_effective"] is False
    assert r_no_sogo_intl["capped_liability_cents"] == 0
    assert r_no_sogo_intl["effective_exclusion_cents"] == 0

    # 11. Inactive s. 17(2) evasion flag (foreign_law_clause_selected=False) does NOT suppress s. 17(1).
    r_s17_1_decoupled = execute_tool(
        TOOL,
        _base(
            liability_category="sogo_s16_quality_fitness",
            party_role="consumer",
            proper_law_is_hk_only_by_choice=True,
            foreign_law_clause_selected=False,
            foreign_law_evasion_or_hk_consumer=True,
        ),
    )
    assert r_s17_1_decoupled["s17_anti_evasion_triggered"] is False
    assert r_s17_1_decoupled["s17_1_hk_choice_disapplies_ss7_to_12"] is True
    assert r_s17_1_decoupled["exemption_outcome"] == "exempt_s17_1_hk_choice"

    # 12. International supply + death/PI carries concise s16_s7_1_note.
    r_intl_pi = execute_tool(
        TOOL,
        _base(
            liability_category="death_personal_injury_negligence",
            party_role="b2b_non_consumer",
            parties_different_states=True,
            has_cross_border_carriage_or_offer_delivery=True,
        ),
    )
    assert r_intl_pi["exemption_outcome"] == "void_absolute"
    assert isinstance(r_intl_pi["s16_s7_1_note"], str)
    assert "s. 16(1)" in r_intl_pi["s16_s7_1_note"]
    assert r_s17_1_decoupled["s16_s7_1_note"] is None


def test_cap71_claim_cap_boundary_and_monotonicity() -> None:
    cap = 5_000_000
    prev_capped = -1
    for claim in [0, 1, cap - 1, cap, cap + 1, cap * 3]:
        r = execute_tool(
            TOOL,
            _base(
                liability_category="other_negligence_loss",
                party_role="b2b_non_consumer",
                reasonableness_test_satisfied=True,
                claim_amount_cents=claim,
                proposed_liability_cap_cents=cap,
            ),
        )
        assert r["capped_liability_cents"] + r["effective_exclusion_cents"] == claim
        assert r["capped_liability_cents"] == min(claim, cap)
        assert r["capped_liability_cents"] >= prev_capped
        prev_capped = r["capped_liability_cents"]


@pytest.mark.parametrize(
    "bad_payload",
    [
        {},
        _base(contract_date="2026-6-1"),
        _base(contract_date="1899-12-31"),
        _base(contract_date="2101-01-01"),
        _base(contract_date=" 2026-06-01"),
        _base(contract_date="2026-06-01 "),
        _base(liability_category="unknown_cat"),
        _base(party_role="unknown_role"),
        _base(schedule1_category="unknown_sch1"),
        _base(sch2_factors_met_count=-1),
        _base(sch2_factors_met_count=MAX_SCH2_FACTORS + 1),
        _base(days_retained_after_delivery=MAX_DAYS + 1),
        _base(reasonable_inspection_days=0),
        _base(reasonable_inspection_days=-1),
        _base(claim_amount_cents=-1),
        _base(claim_amount_cents=MAX_AMOUNT_CENTS + 1),
        _base(proposed_liability_cap_cents=True),
        _base(is_written_standard_terms="yes"),
        _base(extra_unknown_key=1),
        _base(claim_amount_cents=None),
    ],
)
def test_cap26_cap71_http_422_validation(bad_payload: dict[str, Any]) -> None:
    RATE_LIMITER.configure(limit_rpm=None)
    client = TestClient(app)
    try:
        resp = client.post(f"/v1/eval/{TOOL}", json=bad_payload)
        assert resp.status_code == 422, (bad_payload, resp.status_code, resp.text)
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
