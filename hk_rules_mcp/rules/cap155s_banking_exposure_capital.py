"""Clean-room HK Banking Ordinance (Cap. 155 Sch. 7 / s. 14) & Cap. 155S Exposure Limits Rules evaluator (?packs=securities)."""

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
FACT_FILE = "facts/cap155s_banking_exposure_capital.json"
RULE_ID = "hkma.cap155s.banking_exposure_capital"
VERIFICATION_TIER = "tier3_lean4_proved"
LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Banking.ExposureCapital.cap155_sch7_capital_floors_exact",
    "HKRules.Rules.Banking.ExposureCapital.cap155_deposit_size_and_maturity_gates",
    "HKRules.Rules.Banking.ExposureCapital.cap155s_commencement_and_ln152_cutoff_routing",
    "HKRules.Rules.Banking.ExposureCapital.cap155s_part7_large_exposure_gsib_gate",
    "HKRules.Rules.Banking.ExposureCapital.cap155s_part2_equity_exposure_cap",
    "HKRules.Rules.Banking.ExposureCapital.cap155s_part8_connected_party_caps",
    "HKRules.Rules.Banking.ExposureCapital.cap155s_gsib_limit_strictly_tighter_than_general",
    "HKRules.Rules.Banking.ExposureCapital.cap155s_tier1_capital_and_paid_up_monotonic",
)

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap155s_exposure_limits_commencement": "2019-07-01",
    "cap155s_ln152_2025_ascp_20m_commencement": "2026-01-01",
}

AI_TIERS: tuple[str, ...] = (
    "licensed_bank",
    "restricted_licence_bank",
    "deposit_taking_company",
)

BPS_DENOM = 10_000
MAX_AMOUNT_CENTS = 10**15
MAX_MONTHS = 1200
MIN_YEAR = 1900
MAX_YEAR = 2100

_PROPERTIES: dict[str, Any] = {
    "assessment_date": {
        "type": "string",
        "format": "date",
        "description": (
            "Assessment date in YYYY-MM-DD format (1900-01-01 to 2100-12-31). "
            "Cap. 155S commences 2019-07-01; L.N. 152 of 2025 r. 87(c) HK$20M ASCP cap commences 2026-01-01."
        ),
    },
    "ai_tier": {
        "type": "string",
        "enum": list(AI_TIERS),
        "description": "Authorized institution tier under Cap. 155: licensed_bank, restricted_licence_bank, or deposit_taking_company.",
    },
    "paid_up_capital_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Paid-up share capital (incl. share premium net of debit balance) in integer HK cents (Sch. 7 para. 6).",
    },
    "deposit_amount_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Deposit principal amount in integer HK cents (s. 14 / Sch. 1 floor check: LB any, RLB >= HK$500k, DTC >= HK$100k).",
    },
    "deposit_maturity_months": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_MONTHS,
        "default": 0,
        "description": "Original deposit term to maturity in integer months (DTC requires >= 3 months).",
    },
    "tier1_capital_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Tier 1 capital in integer HK cents for Cap. 155S percentage concentration caps.",
    },
    "single_counterparty_exposure_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Aggregate exposure to a single counterparty or linked counterparty group (Cap. 155S Part 7 r. 44) in HK cents.",
    },
    "is_local_gsib": {
        "type": "boolean",
        "default": False,
        "description": "True if the AI is designated as a local G-SIB (triggers r. 44(2) 15% cap when exposed to a G-SIB-linked group).",
    },
    "counterparty_is_gsib": {
        "type": "boolean",
        "default": False,
        "description": "True if the counterparty or linked counterparty group includes a G-SIB.",
    },
    "equity_exposure_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Aggregate non-exempt equity exposure (Cap. 155S Part 2 r. 11) in integer HK cents.",
    },
    "connected_parties_total_exposure_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Aggregate exposure to all connected parties (ACPE, Cap. 155S Part 8 r. 87(a)) in integer HK cents.",
    },
    "connected_natural_persons_total_exposure_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Aggregate exposure to all connected natural persons (ACNPE, Cap. 155S Part 8 r. 87(b)) in integer HK cents.",
    },
    "single_connected_natural_person_exposure_cents": {
        "type": "integer",
        "minimum": 0,
        "maximum": MAX_AMOUNT_CENTS,
        "default": 0,
        "description": "Aggregate single connected party exposure to one connected natural person (ASCP, Part 8 r. 87(c)) in integer HK cents.",
    },
}

_ALLOWED_KEYS = frozenset(_PROPERTIES)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap155s_banking_exposure_eval",
        "description": (
            "Evaluates Hong Kong Banking Ordinance (Cap. 155 Sch. 7 para. 6 & s. 14) three-tier AI "
            "capital/deposit/maturity gates (Licensed Bank HK$300M, RLB HK$100M / >=HK$500k deposit, "
            "DTC HK$25M / >=HK$100k & >=3 months) and Banking (Exposure Limits) Rules (Cap. 155S Parts 2, 7, 8) "
            "in exact integer cents: Part 7 r. 44 single counterparty 25% vs local G-SIB-to-G-SIB 15% of Tier 1, "
            "Part 2 r. 11 equity exposure 25%, and Part 8 r. 87 connected-party caps (15% ACPE, 5% ACNPE, and "
            "date-routed ASCP natural-person cap: flat HK$10M pre-2026-01-01 vs lower of HK$20M and 5% of "
            "Tier 1 capital from 2026-01-01 under L.N. 152 of 2025 r. 34)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["assessment_date", "ai_tier"],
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


def _cap_cents(tier1_cents: int, bps: int) -> int:
    return (tier1_cents * bps) // BPS_DENOM


def handle_hk_cap155s_banking_exposure_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    unknown = arguments.keys() - _ALLOWED_KEYS
    if unknown:
        raise ValueError(f"Unknown argument(s): {', '.join(sorted(unknown))}")
    if any(value is None for value in arguments.values()):
        raise ValueError("Omit unused fields instead of passing null.")

    assessment_date = _strict_date_iso(arguments, "assessment_date")
    if "ai_tier" not in arguments:
        raise ValueError("Missing required string field 'ai_tier'.")
    ai_tier = req_enum(arguments, "ai_tier", AI_TIERS)
    paid_up_cents = req_int(arguments, "paid_up_capital_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    deposit_cents = req_int(arguments, "deposit_amount_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    deposit_months = req_int(arguments, "deposit_maturity_months", default=0, min_val=0, max_val=MAX_MONTHS)
    tier1_cents = req_int(arguments, "tier1_capital_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    single_exp_cents = req_int(arguments, "single_counterparty_exposure_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    is_local_gsib = req_bool(arguments, "is_local_gsib", default=False)
    cp_is_gsib = req_bool(arguments, "counterparty_is_gsib", default=False)
    equity_exp_cents = req_int(arguments, "equity_exposure_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    acpe_exp_cents = req_int(arguments, "connected_parties_total_exposure_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    acnpe_exp_cents = req_int(
        arguments, "connected_natural_persons_total_exposure_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS
    )
    ascp_exp_cents = req_int(
        arguments, "single_connected_natural_person_exposure_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS
    )

    facts = load_fact_json(FACT_FILE)
    tier_cfg = facts["ai_tiers"][ai_tier]
    lim = facts["exposure_limits"]

    cap155s_in_force = assessment_date >= facts["cap155s_commencement_date"]
    ln152_2025_in_force = assessment_date >= facts["ln152_2025_commencement_date"]
    if not cap155s_in_force:
        connected_regime = "pre_cap155s"
    elif ln152_2025_in_force:
        connected_regime = "cap155s_ln152_2025_ascp_20m"
    else:
        connected_regime = "cap155s_2019_ascp_10m"

    req_capital_floor_cents = tier_cfg["min_paid_up_capital_cents"]
    min_deposit_cents = tier_cfg["min_deposit_cents"]
    min_maturity_months = tier_cfg["min_maturity_months"]

    capital_compliant = paid_up_cents >= req_capital_floor_cents
    capital_shortfall_cents = 0 if capital_compliant else (req_capital_floor_cents - paid_up_cents)
    deposit_size_compliant = deposit_cents >= min_deposit_cents
    deposit_maturity_compliant = deposit_months >= min_maturity_months
    deposit_gate_compliant = deposit_size_compliant and deposit_maturity_compliant
    tier_gate_compliant = capital_compliant and deposit_gate_compliant

    gsib_pair_limit_applied = is_local_gsib and cp_is_gsib
    single_limit_bps = lim["part7_gsib_pair_r44_2_bps"] if gsib_pair_limit_applied else lim["part7_single_counterparty_r44_1_bps"]
    single_limit_cents = _cap_cents(tier1_cents, single_limit_bps)
    single_compliant = (not cap155s_in_force) or (single_exp_cents <= single_limit_cents)
    single_excess_cents = 0 if single_compliant else (single_exp_cents - single_limit_cents)

    equity_limit_bps = lim["part2_equity_r11_bps"]
    equity_limit_cents = _cap_cents(tier1_cents, equity_limit_bps)
    equity_compliant = (not cap155s_in_force) or (equity_exp_cents <= equity_limit_cents)
    equity_excess_cents = 0 if equity_compliant else (equity_exp_cents - equity_limit_cents)

    acpe_limit_bps = lim["part8_acpe_r87a_bps"]
    acpe_limit_cents = _cap_cents(tier1_cents, acpe_limit_bps)
    acpe_compliant = (not cap155s_in_force) or (acpe_exp_cents <= acpe_limit_cents)
    acpe_excess_cents = 0 if acpe_compliant else (acpe_exp_cents - acpe_limit_cents)

    acnpe_limit_bps = lim["part8_acnpe_r87b_bps"]
    acnpe_limit_cents = _cap_cents(tier1_cents, acnpe_limit_bps)
    acnpe_compliant = (not cap155s_in_force) or (acnpe_exp_cents <= acnpe_limit_cents)
    acnpe_excess_cents = 0 if acnpe_compliant else (acnpe_exp_cents - acnpe_limit_cents)

    ascp_monetary_cap_cents = (
        lim["part8_ascp_natural_person_2026_cap_cents"]
        if ln152_2025_in_force
        else lim["part8_ascp_natural_person_pre_2026_cap_cents"]
    )
    ascp_limit_cents = (
        min(ascp_monetary_cap_cents, acnpe_limit_cents)
        if ln152_2025_in_force
        else ascp_monetary_cap_cents
    )
    ascp_compliant = (not cap155s_in_force) or (ascp_exp_cents <= ascp_limit_cents)
    ascp_excess_cents = 0 if ascp_compliant else (ascp_exp_cents - ascp_limit_cents)

    exposure_limits_compliant = (
        single_compliant and equity_compliant and acpe_compliant and acnpe_compliant and ascp_compliant
    )
    overall_compliant = tier_gate_compliant and exposure_limits_compliant

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "assessment_date": assessment_date,
        "ai_tier": ai_tier,
        "cap155s_in_force": cap155s_in_force,
        "ln152_2025_in_force": ln152_2025_in_force,
        "connected_regime": connected_regime,
        "required_capital_floor_cents": req_capital_floor_cents,
        "capital_compliant": capital_compliant,
        "capital_shortfall_cents": capital_shortfall_cents,
        "min_deposit_cents": min_deposit_cents,
        "min_maturity_months": min_maturity_months,
        "deposit_size_compliant": deposit_size_compliant,
        "deposit_maturity_compliant": deposit_maturity_compliant,
        "deposit_gate_compliant": deposit_gate_compliant,
        "tier_gate_compliant": tier_gate_compliant,
        "gsib_pair_limit_applied": gsib_pair_limit_applied,
        "single_counterparty_limit_bps": single_limit_bps,
        "single_counterparty_limit_cents": single_limit_cents,
        "single_counterparty_compliant": single_compliant,
        "single_counterparty_excess_cents": single_excess_cents,
        "equity_limit_bps": equity_limit_bps,
        "equity_limit_cents": equity_limit_cents,
        "equity_compliant": equity_compliant,
        "equity_excess_cents": equity_excess_cents,
        "acpe_limit_bps": acpe_limit_bps,
        "acpe_limit_cents": acpe_limit_cents,
        "acpe_compliant": acpe_compliant,
        "acpe_excess_cents": acpe_excess_cents,
        "acnpe_limit_bps": acnpe_limit_bps,
        "acnpe_limit_cents": acnpe_limit_cents,
        "acnpe_compliant": acnpe_compliant,
        "acnpe_excess_cents": acnpe_excess_cents,
        "ascp_monetary_cap_cents": ascp_monetary_cap_cents,
        "ascp_limit_cents": ascp_limit_cents,
        "ascp_compliant": ascp_compliant,
        "ascp_excess_cents": ascp_excess_cents,
        "exposure_limits_compliant": exposure_limits_compliant,
        "overall_compliant": overall_compliant,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS: dict[str, Any] = {
    "hk_cap155s_banking_exposure_eval": handle_hk_cap155s_banking_exposure_eval,
}
