"""Clean-room HK Insurance Ordinance (Cap. 41), Cap. 41R RBC & Cap. 41U (eff. 2024-07-01), and IA GL24 evaluator (?packs=securities)."""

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

PACK = "securities"
FACT_FILE = "facts/cap41_rbc_intermediary_gates.json"
RULE_ID = "ia.cap41.rbc_intermediary_gates"
VERIFICATION_TIER = "tier3_lean4_proved"
LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Insurance.RbcIntermediary.cap41_rbc_commencement_routing",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41_paid_up_capital_floors",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41r_mca_is_ceil_half_pca",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41r_pca_implies_mca_and_intervention_levels",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41r_tier2_capital_cap",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41_intermediary_licence_and_renewal_gate",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41_gl24_cpd_and_elearning_cap",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41_s80_s81_penalty_ceiling_exact",
    "HKRules.Rules.Insurance.RbcIntermediary.cap41_capital_and_cpd_monotonic",
)

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap41r_rbc_commencement": "2024-07-01",
    "cap41u_commencement": "2024-07-01",
    "ia_gl24_elearning_cap_removal": "2025-08-01",
}

INSURER_CATEGORIES: tuple[str, ...] = ("general", "long_term", "composite", "statutory", "captive", "marine")
MAX_AMOUNT_CENTS = 10**15
MAX_MONTHS = 1200
MAX_DAYS = 3650
MAX_CPD_TENTHS = 10_000
MIN_YEAR = 1900
MAX_YEAR = 2100

_PROPERTIES: dict[str, Any] = {
    "assessment_date": {
        "type": "string",
        "format": "date",
        "description": "Assessment date in YYYY-MM-DD format (1900-01-01 to 2100-12-31; Cap. 41R/41U commence 2024-07-01; GL24 removes 5.0h e-learning cap 2025-08-01).",
    },
    "insurer_category": {
        "type": "string",
        "enum": list(INSURER_CATEGORIES),
        "description": "Authorized insurer category under Cap. 41 / Cap. 41U: general, long_term, composite, statutory, captive, or marine.",
    },
    "paid_up_capital_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Paid-up share capital in integer HK cents (1 HKD = 100).",
    },
    "capital_base_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Eligible RBC capital base under Cap. 41R in integer HK cents.",
    },
    "pca_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Prescribed Capital Amount (PCA) under Cap. 41R in integer HK cents.",
    },
    "tier2_capital_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Tier 2 capital counted within the capital base in integer HK cents (capped at 50% of PCA).",
    },
    "licence_duration_months": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_MONTHS,
        "default": 36,
        "description": "Licensed insurance intermediary licence validity term in months (s. 64ZY ceiling: 36 months).",
    },
    "renewal_days_before_expiry": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_DAYS,
        "default": 45,
        "description": "Days before licence expiry that renewal application is lodged (s. 64ZX continuation gate: >= 45 days).",
    },
    "cpd_non_elearning_hours_tenths": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_CPD_TENTHS,
        "default": 150,
        "description": "Non-e-learning CPD hours in integer tenths (e.g. 15.0h = 150; GL24 annual minimum: 150).",
    },
    "cpd_elearning_hours_tenths": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_CPD_TENTHS,
        "default": 0,
        "description": "E-learning CPD hours in integer tenths (GL24 historical 5.0h = 50 cap removed permanently eff. 2025-08-01).",
    },
    "cpd_ethics_hours_tenths": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_CPD_TENTHS,
        "default": 30,
        "description": "Ethics or regulations CPD hours in integer tenths (subset of total CPD; GL24 annual minimum: 3.0h = 30).",
    },
    "misconduct_alleged": {
        "type": "boolean",
        "default": False,
        "description": "True if regulated-person misconduct under Cap. 41 ss. 80-81 triggers pecuniary penalty ceiling.",
    },
    "profit_or_loss_avoided_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Profit gained or loss avoided from misconduct in integer HK cents (3x vs HK$10M ceiling).",
    },
}

_ALLOWED_KEYS = frozenset(_PROPERTIES)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap41_rbc_intermediary_eval",
        "description": (
            "Evaluates Hong Kong Insurance Ordinance (Cap. 41) paid-up capital floors, "
            "Cap. 41R Risk-Based Capital (effective 2024-07-01; Cap. 41U captive and marine carve-out eff. 2024-07-01) "
            "Prescribed Capital Amount (PCA >= 100%), Minimum Capital Amount (MCA = ceil(50% of PCA)), "
            "r. 5 HK$20M absolute floor and 50% PCA Tier 2 cap, plus licensed insurance intermediary gates "
            "(s. 64ZY 36-month validity, s. 64ZX 45-day renewal continuation, non-statutory IA GL24 15.0h CPD / "
            "5.0h e-learning cap before 2025-08-01 and uncapped e-learning eff. 2025-08-01 / "
            "3.0h ethics or regulations in integer tenths), and ss. 80-81 pecuniary penalty ceiling "
            "(max(HK$10M, 3x profit gained or loss avoided))."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["assessment_date", "insurer_category"],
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


def handle_hk_cap41_rbc_intermediary_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    unknown = arguments.keys() - _ALLOWED_KEYS
    if unknown:
        raise ValueError(f"Unknown argument(s): {', '.join(sorted(unknown))}")
    if any(value is None for value in arguments.values()):
        raise ValueError("Omit unused fields instead of passing null.")

    assessment_date = _strict_date_iso(arguments, "assessment_date")
    if "insurer_category" not in arguments:
        raise ValueError("Missing required field 'insurer_category'.")
    insurer_category = req_enum(arguments, "insurer_category", INSURER_CATEGORIES)
    paid_up_cents = req_int(arguments, "paid_up_capital_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    capital_base_cents = req_int(arguments, "capital_base_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    pca_cents = req_int(arguments, "pca_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    tier2_cents = req_int(arguments, "tier2_capital_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    licence_months = req_int(arguments, "licence_duration_months", default=36, min_val=0, max_val=MAX_MONTHS)
    renewal_days = req_int(arguments, "renewal_days_before_expiry", default=45, min_val=0, max_val=MAX_DAYS)
    cpd_non_el = req_int(arguments, "cpd_non_elearning_hours_tenths", default=150, min_val=0, max_val=MAX_CPD_TENTHS)
    cpd_el = req_int(arguments, "cpd_elearning_hours_tenths", default=0, min_val=0, max_val=MAX_CPD_TENTHS)
    cpd_ethics = req_int(arguments, "cpd_ethics_hours_tenths", default=30, min_val=0, max_val=MAX_CPD_TENTHS)
    if cpd_ethics > cpd_non_el + cpd_el:
        raise ValueError(
            "cpd_ethics_hours_tenths cannot exceed total submitted CPD hours "
            "(cpd_non_elearning_hours_tenths + cpd_elearning_hours_tenths)."
        )
    misconduct_alleged = req_bool(arguments, "misconduct_alleged", default=False)
    profit_loss_cents = req_int(arguments, "profit_or_loss_avoided_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)

    facts = load_fact_json(FACT_FILE)
    floors = facts["paid_up_capital_floors_cents"]
    penalty_facts = facts["disciplinary_penalty"]

    rbc_in_force = assessment_date >= facts["rbc_commencement_date"]
    is_cap41u_category = insurer_category in ("captive", "marine")
    rbc_applicable = rbc_in_force and (not is_cap41u_category)

    if not rbc_in_force:
        capital_regime = "cap41_pre_rbc_statutory"
    elif insurer_category == "captive":
        capital_regime = "cap41u_captive"
    elif insurer_category == "marine":
        capital_regime = "cap41u_marine"
    else:
        capital_regime = "cap41r_rbc_2024"

    required_paid_up_cents = floors[insurer_category]
    paid_up_compliant = paid_up_cents >= required_paid_up_cents
    paid_up_shortfall_cents = 0 if paid_up_compliant else (required_paid_up_cents - paid_up_cents)

    mca_ratio_bps = facts["rbc_mca_pca_ratio_bps"]
    tier2_cap_bps = facts["rbc_tier2_pca_cap_bps"]

    if rbc_applicable:
        mca_cents = (pca_cents * mca_ratio_bps + 9999) // 10_000
        rbc_floor_cents = facts["rbc_r5_absolute_floor_cents"]
        required_capital_base_cents = max(pca_cents, mca_cents, rbc_floor_cents)
        pca_compliant = capital_base_cents >= pca_cents
        mca_compliant = capital_base_cents >= mca_cents
        rbc_floor_compliant = capital_base_cents >= rbc_floor_cents
        pca_shortfall_cents = 0 if pca_compliant else (pca_cents - capital_base_cents)
        mca_shortfall_cents = 0 if mca_compliant else (mca_cents - capital_base_cents)
        rbc_floor_shortfall_cents = 0 if rbc_floor_compliant else (rbc_floor_cents - capital_base_cents)
        tier2_cap_cents = (pca_cents * tier2_cap_bps) // 10_000
        tier2_compliant = tier2_cents <= tier2_cap_cents
        if capital_base_cents < mca_cents:
            rbc_intervention_level = "below_mca_critical"
        elif capital_base_cents < pca_cents:
            rbc_intervention_level = "below_pca_supervisory"
        elif capital_base_cents < rbc_floor_cents:
            rbc_intervention_level = "below_r5_floor"
        else:
            rbc_intervention_level = "above_all_controls"
    else:
        mca_cents = 0
        rbc_floor_cents = 0
        required_capital_base_cents = required_paid_up_cents
        pca_compliant = True
        mca_compliant = True
        rbc_floor_compliant = True
        pca_shortfall_cents = 0
        mca_shortfall_cents = 0
        rbc_floor_shortfall_cents = 0
        tier2_cap_cents = 0
        tier2_compliant = True
        rbc_intervention_level = "not_applicable"

    insurer_capital_compliant = (
        paid_up_compliant and pca_compliant and mca_compliant and rbc_floor_compliant and tier2_compliant
    )

    licence_max_months = facts["intermediary_licence_max_months"]
    renewal_min_days = facts["intermediary_renewal_advance_days"]
    cpd_min_tenths = facts["cpd_annual_min_hours_tenths"]
    cpd_ethics_min_tenths = facts["cpd_ethics_min_hours_tenths"]
    cpd_el_max_tenths = facts["cpd_elearning_max_hours_tenths_pre_2025_08"]
    cpd_elearning_cap_applies = assessment_date < facts["gl24_elearning_cap_removal_date"]

    licence_validity_compliant = licence_months <= licence_max_months
    renewal_continuation_s64zx = renewal_days >= renewal_min_days

    if cpd_elearning_cap_applies:
        creditable_elearning_tenths = min(cpd_el, cpd_el_max_tenths)
        cpd_elearning_within_cap = cpd_el <= cpd_el_max_tenths
    else:
        creditable_elearning_tenths = cpd_el
        cpd_elearning_within_cap = True
    creditable_total_cpd_tenths = cpd_non_el + creditable_elearning_tenths
    cpd_total_compliant = creditable_total_cpd_tenths >= cpd_min_tenths
    cpd_ethics_compliant = cpd_ethics >= cpd_ethics_min_tenths
    cpd_compliant = cpd_total_compliant and cpd_ethics_compliant
    cpd_total_shortfall_tenths = 0 if cpd_total_compliant else (cpd_min_tenths - creditable_total_cpd_tenths)
    cpd_ethics_shortfall_tenths = 0 if cpd_ethics_compliant else (cpd_ethics_min_tenths - cpd_ethics)
    intermediary_compliant = licence_validity_compliant and cpd_compliant

    flat_cap_cents = penalty_facts["flat_cap_cents"]
    multiplier = penalty_facts["profit_loss_multiplier"]
    multiplied_cents = multiplier * profit_loss_cents
    three_times_exceeds_flat_cap = multiplied_cents > flat_cap_cents
    misconduct_penalty_ceiling_cents = max(flat_cap_cents, multiplied_cents) if misconduct_alleged else 0

    overall_compliant = insurer_capital_compliant and intermediary_compliant and (not misconduct_alleged)

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "assessment_date": assessment_date,
        "insurer_category": insurer_category,
        "rbc_in_force": rbc_in_force,
        "rbc_applicable": rbc_applicable,
        "capital_regime": capital_regime,
        "required_paid_up_capital_cents": required_paid_up_cents,
        "paid_up_capital_compliant": paid_up_compliant,
        "paid_up_capital_shortfall_cents": paid_up_shortfall_cents,
        "mca_cents": mca_cents,
        "rbc_absolute_floor_cents": rbc_floor_cents,
        "required_capital_base_cents": required_capital_base_cents,
        "pca_compliant": pca_compliant,
        "mca_compliant": mca_compliant,
        "rbc_floor_compliant": rbc_floor_compliant,
        "pca_shortfall_cents": pca_shortfall_cents,
        "mca_shortfall_cents": mca_shortfall_cents,
        "rbc_floor_shortfall_cents": rbc_floor_shortfall_cents,
        "rbc_tier2_cap_cents": tier2_cap_cents,
        "rbc_tier2_compliant": tier2_compliant,
        "rbc_intervention_level": rbc_intervention_level,
        "insurer_capital_compliant": insurer_capital_compliant,
        "licence_validity_compliant": licence_validity_compliant,
        "renewal_continuation_s64zx": renewal_continuation_s64zx,
        "cpd_elearning_cap_applies": cpd_elearning_cap_applies,
        "creditable_elearning_tenths": creditable_elearning_tenths,
        "creditable_total_cpd_tenths": creditable_total_cpd_tenths,
        "cpd_elearning_within_cap": cpd_elearning_within_cap,
        "cpd_total_compliant": cpd_total_compliant,
        "cpd_ethics_compliant": cpd_ethics_compliant,
        "cpd_total_shortfall_tenths": cpd_total_shortfall_tenths,
        "cpd_ethics_shortfall_tenths": cpd_ethics_shortfall_tenths,
        "cpd_compliant": cpd_compliant,
        "intermediary_compliant": intermediary_compliant,
        "misconduct_alleged": misconduct_alleged,
        "three_times_exceeds_flat_cap": three_times_exceeds_flat_cap,
        "misconduct_penalty_ceiling_cents": misconduct_penalty_ceiling_cents,
        "overall_compliant": overall_compliant,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS = {"hk_cap41_rbc_intermediary_eval": handle_hk_cap41_rbc_intermediary_eval}
