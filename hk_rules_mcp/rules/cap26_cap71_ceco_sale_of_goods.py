"""Clean-room HK Control of Exemption Clauses Ordinance (Cap. 71) & Sale of Goods Ordinance (Cap. 26) evaluator (?packs=statutes)."""

from __future__ import annotations

from typing import Any

from hk_rules_mcp.rules import (
    fact_pin_for,
    load_fact_json,
    req_bool,
    req_enum,
    req_int,
    req_iso_date,
)

PACK = "statutes"
FACT_FILE = "facts/cap26_cap71_ceco_sale_of_goods.json"
RULE_ID = "hksar.cap26_cap71.ceco_sale_of_goods"
VERIFICATION_TIER = "tier3_lean4_proved"
LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_commencement_date_routing",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s7_1_death_pi_absolute_bar",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s11_1_title_never_excludable",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s11_consumer_vs_b2b_goods_terms",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s15_consumer_arbitration_gate",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_s16_s17_scope_exemption_and_evasion",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_schedule1_scope_excludes_ss7_8_9_only",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap26_no_sogo_implied_term_coherent",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap26_s37_examination_gate_and_rejection",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_liability_conservation_and_bounds",
    "HKRules.Rules.Cap71.CecoSaleOfGoods.cap71_claim_amount_monotonic",
)

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap71_ceco_commencement": "1990-12-01",
}

LIABILITY_CATEGORIES: tuple[str, ...] = (
    "death_personal_injury_negligence",
    "other_negligence_loss",
    "contract_breach_term",
    "consumer_indemnity",
    "consumer_goods_guarantee",
    "sogo_s14_title",
    "sogo_s15_description",
    "sogo_s16_quality_fitness",
    "sogo_s17_sample",
    "consumer_arbitration_predispute",
)

SOGO_CATEGORIES: frozenset[str] = frozenset(
    {
        "sogo_s14_title",
        "sogo_s15_description",
        "sogo_s16_quality_fitness",
        "sogo_s17_sample",
    }
)

PARTY_ROLES: tuple[str, ...] = (
    "consumer",
    "b2b_non_consumer",
    "private_non_business",
)

SCHEDULE1_CATEGORIES: tuple[str, ...] = (
    "none",
    "insurance",
    "land_interest",
    "intellectual_property",
    "company_formation_dissolution",
    "securities_creation_transfer",
    "marine_salvage_towage_charterparty",
)

VOID_OUTCOMES: frozenset[str] = frozenset(
    {"void_absolute", "void_consumer", "void_unreasonable"}
)

# Caller-overridable convenience default (Cap. 26 s. 59: "reasonable time" is a question of fact).
DEFAULT_REASONABLE_INSPECTION_DAYS = 14
MAX_AMOUNT_CENTS = 10**15
MAX_DAYS = 36_500
MAX_SCH2_FACTORS = 5
MIN_YEAR = 1900
MAX_YEAR = 2100

_PROPERTIES: dict[str, Any] = {
    "contract_date": {
        "type": "string",
        "format": "date",
        "description": (
            "Contract formation date in YYYY-MM-DD format (1900-01-01 to 2100-12-31). "
            "Cap. 71 commenced on 1990-12-01 (Ord. 59 of 1989)."
        ),
    },
    "liability_category": {
        "type": "string",
        "enum": list(LIABILITY_CATEGORIES),
        "description": "Liability or implied-term category under Cap. 71 ss. 7-11/15 and Cap. 26 ss. 14-17.",
    },
    "party_role": {
        "type": "string",
        "enum": list(PARTY_ROLES),
        "description": "Buyer/claimant capacity under Cap. 71 s. 4: consumer, b2b_non_consumer, or private_non_business.",
    },
    "is_written_standard_terms": {
        "type": "boolean",
        "default": False,
        "description": "True if contracting on the relying party's written standard terms of business (triggers Cap. 71 s. 8 in B2B).",
    },
    "is_goods_supply_contract": {
        "type": "boolean",
        "default": True,
        "description": "True if sale of goods or contract under which possession/ownership of goods passes.",
    },
    "is_non_contractual_notice": {
        "type": "boolean",
        "default": False,
        "description": "True if exemption relies on a non-contractual notice rather than a contract term (Cap. 71 s. 7 vs s. 16).",
    },
    "parties_different_states": {
        "type": "boolean",
        "default": False,
        "description": "True if parties' places of business or habitual residences are in different states/territories (Cap. 71 s. 16).",
    },
    "has_cross_border_carriage_or_offer_delivery": {
        "type": "boolean",
        "default": False,
        "description": "True if Cap. 71 s. 16 cross-border carriage, offer/acceptance, or delivery limb is satisfied.",
    },
    "proper_law_is_hk_only_by_choice": {
        "type": "boolean",
        "default": False,
        "description": "True if HK law is the proper law solely by party choice and foreign law would otherwise govern (Cap. 71 s. 17(1), disapplies ss. 7-12 only; s. 15 unaffected).",
    },
    "foreign_law_clause_selected": {
        "type": "boolean",
        "default": False,
        "description": "True if the contract contains a term applying or purporting to apply foreign (non-HK) governing law (required for Cap. 71 s. 17(2) anti-evasion check).",
    },
    "foreign_law_evasion_or_hk_consumer": {
        "type": "boolean",
        "default": False,
        "description": "True if a foreign governing-law term aims to evade Cap. 71 or consumer is habitually resident in HK with essential steps in HK (s. 17(2)).",
    },
    "schedule1_category": {
        "type": "string",
        "enum": list(SCHEDULE1_CATEGORIES),
        "default": "none",
        "description": "Cap. 71 Schedule 1 contract category (excludes ss. 7-9 only; never excludes s. 11 sale of goods or s. 15 arbitration).",
    },
    "reasonableness_test_satisfied": {
        "type": "boolean",
        "default": False,
        "description": "Whether the term satisfies the Cap. 71 s. 3 reasonableness test judged at contract date.",
    },
    "post_dispute_written_consent": {
        "type": "boolean",
        "default": False,
        "description": "True if consumer gave written consent to arbitration after the dispute arose (Cap. 71 s. 15 exception).",
    },
    "sch2_factors_met_count": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_SCH2_FACTORS,
        "default": 0,
        "description": "Informational count (0..5) of Cap. 71 Schedule 2 reasonableness guidelines present (no synthetic pass threshold).",
    },
    "seller_in_course_of_business": {
        "type": "boolean",
        "default": True,
        "description": "True if seller sells goods in the course of a business (required for Cap. 26 s. 16 merchantable quality/fitness).",
    },
    "defect_drawn_to_attention_or_examined": {
        "type": "boolean",
        "default": False,
        "description": "True if defect was specifically drawn to buyer's attention pre-contract or ought to have been revealed on examination (Cap. 26 s. 16(2)).",
    },
    "buyer_intimated_acceptance": {
        "type": "boolean",
        "default": False,
        "description": "True if buyer intimated acceptance to the seller (Cap. 26 s. 37(1)(a)).",
    },
    "buyer_inconsistent_act": {
        "type": "boolean",
        "default": False,
        "description": "True if buyer performed an act inconsistent with seller's ownership after delivery (Cap. 26 s. 37(1)(b)).",
    },
    "days_retained_after_delivery": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_DAYS,
        "default": 0,
        "description": "Integer days buyer retained goods after delivery without intimating rejection (Cap. 26 s. 37(1)(c)).",
    },
    "reasonable_inspection_days": {
        "type": "integer",
        "minimum": 1,
        "maximum": MAX_DAYS,
        "default": DEFAULT_REASONABLE_INSPECTION_DAYS,
        "description": "Caller-supplied factual 'reasonable time' window in integer days (>= 1; Cap. 26 s. 59: question of fact; non-statutory default 14).",
    },
    "had_reasonable_opportunity_to_examine": {
        "type": "boolean",
        "default": True,
        "description": "True if buyer has had a reasonable opportunity to examine goods for conformity (Cap. 26 s. 37(2) gate).",
    },
    "claim_amount_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Gross claim amount in integer HK cents.",
    },
    "proposed_liability_cap_cents": {
        "type": ["integer", "null"],
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": None,
        "description": "Optional contractual cap on liability in integer HK cents (0 means total exclusion; omit or pass null when no cap is specified).",
    },
}

_ALLOWED_KEYS = frozenset(_PROPERTIES)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap26_cap71_ceco_sale_of_goods_eval",
        "description": (
            "Evaluates Hong Kong Control of Exemption Clauses Ordinance (Cap. 71, commenced 1990-12-01) "
            "and Sale of Goods Ordinance (Cap. 26) implied terms and acceptance rules in exact integer HK cents: "
            "s. 7(1) absolute bar on excluding negligence death/personal injury, s. 7(2)/8/9 reasonableness gates, "
            "s. 10 consumer guarantees, s. 11(1)-(3) Cap. 26 title/description/quality/sample controls (consumer vs B2B), "
            "s. 15 pre-dispute consumer arbitration gate (unaffected by s. 17(1) and Sch. 1), "
            "s. 16 international supply contract scope (excludes s. 7(1) death/PI and non-contractual notices), "
            "s. 17(1) HK-law-by-choice carve-out (ss. 7-12 only) and s. 17(2) foreign-law anti-evasion override, "
            "Schedule 1 exclusions (ss. 7-9 only), and Cap. 26 s. 37 deemed acceptance and examination gate."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["contract_date", "liability_category", "party_role"],
            "properties": _PROPERTIES,
            "additionalProperties": False,
        },
    }
]


def _strict_date_iso(arguments: dict[str, Any], key: str) -> str:
    raw = arguments.get(key)
    parsed = req_iso_date(raw, key)
    if parsed.isoformat() != raw:
        raise ValueError(f"{key} must use YYYY-MM-DD.")
    if parsed.year < MIN_YEAR or parsed.year > MAX_YEAR:
        raise ValueError(f"{key} must be between {MIN_YEAR}-01-01 and {MAX_YEAR}-12-31.")
    return parsed.isoformat()


def _no_sogo_section(
    *,
    liability_category: str,
    is_goods_supply_contract: bool,
    seller_in_course_of_business: bool,
) -> str:
    if not is_goods_supply_contract:
        return "Not Cap. 26 sale of goods"
    if liability_category == "sogo_s16_quality_fitness":
        if not seller_in_course_of_business:
            return "Cap. 26 s. 16(2) (non-business seller)"
        return "Cap. 26 s. 16(2) proviso"
    return "Not Cap. 26 sale of goods"


def _route_controlled_clause(
    *,
    liability_category: str,
    party_role: str,
    is_written_standard_terms: bool,
    is_goods_supply_contract: bool,
    seller_in_course_of_business: bool,
    sogo_implied_term_applies: bool,
    reasonableness_test_satisfied: bool,
    post_dispute_written_consent: bool,
) -> tuple[str, str, bool]:
    if liability_category in SOGO_CATEGORIES and not sogo_implied_term_applies:
        return (
            "no_sogo_implied_term",
            _no_sogo_section(
                liability_category=liability_category,
                is_goods_supply_contract=is_goods_supply_contract,
                seller_in_course_of_business=seller_in_course_of_business,
            ),
            False,
        )

    if liability_category == "death_personal_injury_negligence":
        if party_role != "private_non_business":
            return ("void_absolute", "Cap. 71 s. 7(1)", False)
        return ("enforceable_not_controlled", "Cap. 71 s. 6(1) / s. 7(1)", False)

    if liability_category == "other_negligence_loss":
        if party_role != "private_non_business":
            outcome = "enforceable_reasonable" if reasonableness_test_satisfied else "void_unreasonable"
            return (outcome, "Cap. 71 s. 7(2)", True)
        return ("enforceable_not_controlled", "Cap. 71 s. 6(1) / s. 7(2)", False)

    if liability_category == "contract_breach_term":
        if party_role == "consumer" or (party_role == "b2b_non_consumer" and is_written_standard_terms):
            outcome = "enforceable_reasonable" if reasonableness_test_satisfied else "void_unreasonable"
            return (outcome, "Cap. 71 s. 8", True)
        return ("enforceable_not_controlled", "Cap. 71 s. 8", False)

    if liability_category == "consumer_indemnity":
        if party_role == "consumer":
            outcome = "enforceable_reasonable" if reasonableness_test_satisfied else "void_unreasonable"
            return (outcome, "Cap. 71 s. 9", True)
        return ("enforceable_not_controlled", "Cap. 71 s. 9", False)

    if liability_category == "consumer_goods_guarantee":
        if party_role == "consumer":
            return ("void_consumer", "Cap. 71 s. 10", False)
        return ("enforceable_not_controlled", "Cap. 71 s. 10", False)

    if liability_category == "sogo_s14_title":
        return ("void_absolute", "Cap. 71 s. 11(1) / Cap. 26 s. 14", False)

    if liability_category in ("sogo_s15_description", "sogo_s16_quality_fitness", "sogo_s17_sample"):
        cap26_sec = {
            "sogo_s15_description": "Cap. 26 s. 15",
            "sogo_s16_quality_fitness": "Cap. 26 s. 16",
            "sogo_s17_sample": "Cap. 26 s. 17",
        }[liability_category]
        if party_role == "consumer":
            return ("void_consumer", f"Cap. 71 s. 11(2) / {cap26_sec}", False)
        # Under Cap. 71 s. 11(4), s. 11(1)-(3) apply to any sale of goods regardless of seller business status.
        outcome = "enforceable_reasonable" if reasonableness_test_satisfied else "void_unreasonable"
        return (outcome, f"Cap. 71 s. 11(3) / {cap26_sec}", True)

    if liability_category == "consumer_arbitration_predispute":
        if party_role == "consumer" and not post_dispute_written_consent:
            return ("void_consumer", "Cap. 71 s. 15", False)
        return ("enforceable_not_controlled", "Cap. 71 s. 15", False)

    raise ValueError(f"Unsupported liability_category: {liability_category!r}")


def handle_hk_cap26_cap71_ceco_sale_of_goods_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    unknown = arguments.keys() - _ALLOWED_KEYS
    if unknown:
        raise ValueError(f"Unknown argument(s): {', '.join(sorted(unknown))}")
    if any(value is None for key, value in arguments.items() if key != "proposed_liability_cap_cents"):
        raise ValueError("Omit unused fields instead of passing null.")

    facts = load_fact_json(FACT_FILE)
    max_sch2 = int(facts["schedule2_factor_count"])
    sch1_excluded = frozenset(facts["schedule1_excluded_categories"])

    contract_date = _strict_date_iso(arguments, "contract_date")
    if "liability_category" not in arguments:
        raise ValueError("Missing required string field 'liability_category'.")
    liability_category = req_enum(arguments, "liability_category", LIABILITY_CATEGORIES)
    if "party_role" not in arguments:
        raise ValueError("Missing required string field 'party_role'.")
    party_role = req_enum(arguments, "party_role", PARTY_ROLES)

    is_written_standard_terms = req_bool(arguments, "is_written_standard_terms", default=False)
    is_goods_supply_contract = req_bool(arguments, "is_goods_supply_contract", default=True)
    is_non_contractual_notice = req_bool(arguments, "is_non_contractual_notice", default=False)
    parties_different_states = req_bool(arguments, "parties_different_states", default=False)
    has_cross_border_carriage_or_offer_delivery = req_bool(
        arguments, "has_cross_border_carriage_or_offer_delivery", default=False
    )
    proper_law_is_hk_only_by_choice = req_bool(arguments, "proper_law_is_hk_only_by_choice", default=False)
    foreign_law_clause_selected = req_bool(arguments, "foreign_law_clause_selected", default=False)
    foreign_law_evasion_or_hk_consumer = req_bool(
        arguments, "foreign_law_evasion_or_hk_consumer", default=False
    )
    schedule1_category = req_enum(arguments, "schedule1_category", SCHEDULE1_CATEGORIES, default="none")
    reasonableness_test_satisfied = req_bool(arguments, "reasonableness_test_satisfied", default=False)
    post_dispute_written_consent = req_bool(arguments, "post_dispute_written_consent", default=False)
    sch2_factors_met_count = req_int(
        arguments, "sch2_factors_met_count", default=0, min_val=0, max_val=max_sch2
    )
    seller_in_course_of_business = req_bool(arguments, "seller_in_course_of_business", default=True)
    defect_drawn_to_attention_or_examined = req_bool(
        arguments, "defect_drawn_to_attention_or_examined", default=False
    )
    buyer_intimated_acceptance = req_bool(arguments, "buyer_intimated_acceptance", default=False)
    buyer_inconsistent_act = req_bool(arguments, "buyer_inconsistent_act", default=False)
    days_retained_after_delivery = req_int(
        arguments, "days_retained_after_delivery", default=0, min_val=0, max_val=MAX_DAYS
    )
    reasonable_inspection_days = req_int(
        arguments,
        "reasonable_inspection_days",
        default=DEFAULT_REASONABLE_INSPECTION_DAYS,
        min_val=1,
        max_val=MAX_DAYS,
    )
    had_reasonable_opportunity_to_examine = req_bool(
        arguments, "had_reasonable_opportunity_to_examine", default=True
    )
    claim_amount_cents = req_int(
        arguments, "claim_amount_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS
    )
    raw_cap = arguments.get("proposed_liability_cap_cents")
    if raw_cap is None:
        proposed_liability_cap_cents: int | None = None
    else:
        proposed_liability_cap_cents = req_int(
            arguments, "proposed_liability_cap_cents", min_val=0, max_val=MAX_AMOUNT_CENTS
        )

    if liability_category in ("sogo_s14_title", "sogo_s15_description", "sogo_s17_sample"):
        sogo_implied_term_applies = is_goods_supply_contract
    elif liability_category == "sogo_s16_quality_fitness":
        sogo_implied_term_applies = (
            is_goods_supply_contract
            and seller_in_course_of_business
            and (not defect_drawn_to_attention_or_examined)
        )
    else:
        sogo_implied_term_applies = False

    no_sogo_before_scope = (liability_category in SOGO_CATEGORIES) and (not sogo_implied_term_applies)

    cap71_in_force = contract_date >= facts["cap71_commencement_date"]
    is_international_supply_contract = (
        is_goods_supply_contract
        and parties_different_states
        and has_cross_border_carriage_or_offer_delivery
    )
    s16_exempt_applies = (
        cap71_in_force
        and is_international_supply_contract
        and (not is_non_contractual_notice)
        and (liability_category != "consumer_arbitration_predispute")
        and (liability_category != "death_personal_injury_negligence")
    )
    # Cap. 71 s. 17(2) anti-evasion only applies where a foreign governing-law contract term is chosen.
    s17_anti_evasion_triggered = (
        cap71_in_force
        and foreign_law_clause_selected
        and foreign_law_evasion_or_hk_consumer
        and (not is_non_contractual_notice)
    )
    # Non-evasive foreign governing-law clause on a contract (not a non-contractual notice) displaces Cap. 71.
    s17_2_foreign_law_exempt = (
        cap71_in_force
        and foreign_law_clause_selected
        and (not foreign_law_evasion_or_hk_consumer)
        and (not is_non_contractual_notice)
    )
    # Cap. 71 s. 17(1) disapplies ss. 7-12 only for HK law chosen as proper law of a contract (s. 15 & notices unaffected).
    # Inactive s. 17(2) evasion flag (when foreign_law_clause_selected=False) does not suppress s. 17(1).
    s17_1_hk_choice_disapplies_ss7_to_12 = (
        cap71_in_force
        and proper_law_is_hk_only_by_choice
        and (not foreign_law_clause_selected)
        and (not is_non_contractual_notice)
        and (liability_category != "consumer_arbitration_predispute")
    )
    sch1_covered = liability_category in sch1_excluded
    if (
        schedule1_category == "none"
        or not sch1_covered
        or not cap71_in_force
        or is_non_contractual_notice
    ):
        schedule1_applies_to_section = False
    elif schedule1_category == "marine_salvage_towage_charterparty":
        schedule1_applies_to_section = (
            party_role != "consumer" and liability_category != "death_personal_injury_negligence"
        )
    else:
        schedule1_applies_to_section = True

    cap71_applies = (
        cap71_in_force
        and (not no_sogo_before_scope)
        and (not s17_1_hk_choice_disapplies_ss7_to_12)
        and (not s17_2_foreign_law_exempt)
        and (not schedule1_applies_to_section)
        and (not s16_exempt_applies)
    )

    if no_sogo_before_scope:
        exemption_outcome = "no_sogo_implied_term"
        controlling_section = _no_sogo_section(
            liability_category=liability_category,
            is_goods_supply_contract=is_goods_supply_contract,
            seller_in_course_of_business=seller_in_course_of_business,
        )
        reasonableness_required = False
    elif not cap71_in_force:
        exemption_outcome = "pre_commencement_common_law"
        controlling_section = "Cap. 26 s. 57 / common law"
        reasonableness_required = False
    elif s17_1_hk_choice_disapplies_ss7_to_12:
        exemption_outcome = "exempt_s17_1_hk_choice"
        controlling_section = "Cap. 71 s. 17(1)"
        reasonableness_required = False
    elif s17_2_foreign_law_exempt:
        exemption_outcome = "exempt_foreign_law"
        controlling_section = "Cap. 71 s. 17(2)"
        reasonableness_required = False
    elif schedule1_applies_to_section:
        exemption_outcome = "exempt_schedule1"
        controlling_section = "Cap. 71 Sch. 1"
        reasonableness_required = False
    elif s16_exempt_applies:
        exemption_outcome = "exempt_international_supply"
        controlling_section = "Cap. 71 s. 16"
        reasonableness_required = False
    else:
        exemption_outcome, controlling_section, reasonableness_required = _route_controlled_clause(
            liability_category=liability_category,
            party_role=party_role,
            is_written_standard_terms=is_written_standard_terms,
            is_goods_supply_contract=is_goods_supply_contract,
            seller_in_course_of_business=seller_in_course_of_business,
            sogo_implied_term_applies=sogo_implied_term_applies,
            reasonableness_test_satisfied=reasonableness_test_satisfied,
            post_dispute_written_consent=post_dispute_written_consent,
        )

    exemption_held_void = exemption_outcome in VOID_OUTCOMES
    no_sogo_term = exemption_outcome == "no_sogo_implied_term"
    exemption_effective = (not exemption_held_void) and (not no_sogo_term)
    if no_sogo_term:
        capped_liability_cents = 0
        effective_exclusion_cents = 0
    elif exemption_effective and proposed_liability_cap_cents is not None:
        capped_liability_cents = min(claim_amount_cents, proposed_liability_cap_cents)
        effective_exclusion_cents = claim_amount_cents - capped_liability_cents
    else:
        capped_liability_cents = claim_amount_cents
        effective_exclusion_cents = 0

    s37_lapse_of_time_met = (
        is_goods_supply_contract
        and had_reasonable_opportunity_to_examine
        and (days_retained_after_delivery >= reasonable_inspection_days)
    )
    s37_deemed_accepted = (
        is_goods_supply_contract
        and had_reasonable_opportunity_to_examine
        and (buyer_intimated_acceptance or buyer_inconsistent_act or s37_lapse_of_time_met)
    )
    totally_excluded_by_effective_term = (
        sogo_implied_term_applies
        and exemption_effective
        and (proposed_liability_cap_cents is not None)
        and (proposed_liability_cap_cents == 0)
    )
    buyer_may_reject_goods = (
        sogo_implied_term_applies
        and (not totally_excluded_by_effective_term)
        and (not s37_deemed_accepted)
    )
    if not sogo_implied_term_applies:
        remedy_mode = "not_sogo_goods_term"
    elif totally_excluded_by_effective_term:
        remedy_mode = "excluded_by_effective_term"
    elif buyer_may_reject_goods:
        remedy_mode = (
            "reject_with_capped_damages"
            if (exemption_effective and proposed_liability_cap_cents is not None)
            else "reject_and_damages"
        )
    else:
        remedy_mode = "damages_only_warranty"

    s16_s7_1_note = (
        "Cap. 71 s. 16(1) refers to ordinance limits on contract terms generally, "
        "whereas HKSAR DoJ guidance treats s. 7(1) negligence death/PI as non-excludable; "
        "modeled as non-excludable."
        if (
            is_international_supply_contract
            and liability_category == "death_personal_injury_negligence"
        )
        else None
    )

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "contract_date": contract_date,
        "liability_category": liability_category,
        "party_role": party_role,
        "schedule1_category": schedule1_category,
        "cap71_in_force": cap71_in_force,
        "is_international_supply_contract": is_international_supply_contract,
        "s16_exempt_applies": s16_exempt_applies,
        "s17_1_hk_choice_disapplies_ss7_to_12": s17_1_hk_choice_disapplies_ss7_to_12,
        "s17_2_foreign_law_exempt": s17_2_foreign_law_exempt,
        "s17_anti_evasion_triggered": s17_anti_evasion_triggered,
        "schedule1_applies_to_section": schedule1_applies_to_section,
        "cap71_applies": cap71_applies,
        "controlling_section": controlling_section,
        "exemption_outcome": exemption_outcome,
        "exemption_held_void": exemption_held_void,
        "exemption_effective": exemption_effective,
        "reasonableness_required": reasonableness_required,
        "sch2_factors_met_count": sch2_factors_met_count,
        "claim_amount_cents": claim_amount_cents,
        "proposed_liability_cap_cents": proposed_liability_cap_cents,
        "capped_liability_cents": capped_liability_cents,
        "effective_exclusion_cents": effective_exclusion_cents,
        "sogo_implied_term_applies": sogo_implied_term_applies,
        "s37_lapse_of_time_met": s37_lapse_of_time_met,
        "s37_deemed_accepted": s37_deemed_accepted,
        "buyer_may_reject_goods": buyer_may_reject_goods,
        "remedy_mode": remedy_mode,
        "s16_s7_1_note": s16_s7_1_note,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS: dict[str, Any] = {
    "hk_cap26_cap71_ceco_sale_of_goods_eval": handle_hk_cap26_cap71_ceco_sale_of_goods_eval,
}
