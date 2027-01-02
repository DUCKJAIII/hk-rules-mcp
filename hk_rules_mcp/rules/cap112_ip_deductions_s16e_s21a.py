"""Cap. 112 ss. 16E/16EA/16EB/16EC IP Capital Deductions & s. 21A Royalty Deeming Evaluator (?packs=accounting)."""

from __future__ import annotations

from typing import Any

from hk_rules_mcp.rules import (
    apply_schedule_coverage_guard,
    fact_pin_for,
    load_fact_json,
    req_bool,
    req_enum,
    req_int,
    req_iso_date,
)

PACK = "accounting"
FACT_FILE = "facts/cap112_ip_deductions_s16e_s21a.json"
RULE_ID = "ird.cap112.ip_deductions_s16e_s21a"
VERIFICATION_TIER = "tier3_lean4_proved"

IP_DEDUCTION_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16e_immediate_one_year_when_allowed",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ea_spread_bounded_1_to_5",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ea_original_sipr_requires_2011_cutoff",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ea_2018_sipr_requires_2018_cutoff",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16ec_disqualification_zeros_deduction",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.ip_installment_conservation",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s16eb_clawback_capped_and_conserves_proceeds",
)

S21A_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s15_1_ba_requires_2004_cutoff",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_100pct_iff_associate_and_prior_hk_owner",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_standard_rate_cutoff_2003",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_two_tiered_requires_2018_and_eligible",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_two_tiered_never_exceeds_standard",
    "HKRules.Rules.IRD.IpDeductionsS16eS21a.s21a_tax_conservation_and_bounds",
)

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap112_s21a_30pct_deeming_2003": "2003-04-01",
    "cap112_s15_1_ba_offshore_ip_2004": "2004-06-25",
    "cap112_s16ea_sipr_commencement_2011": "2011-12-16",
    "cap112_s16ea_8ip_expansion_2018": "2018-06-29",
}

MODES: tuple[str, ...] = ("ip_capital_deduction", "s21a_royalty_deeming")

IP_CATEGORIES: tuple[str, ...] = (
    "patent_right",
    "know_how",
    "copyright",
    "registered_design",
    "registered_trade_mark",
    "performers_economic_right",
    "protected_layout_design",
    "protected_plant_variety_right",
)

DEEMING_HEADS: tuple[str, ...] = (
    "s15_1_a_film_broadcast",
    "s15_1_b_ip_used_in_hk",
    "s15_1_ba_ip_used_outside_hk_deductible",
)

ENTITY_TYPES: tuple[str, ...] = ("corporation", "unincorporated")

MAX_CENTS_BOUND = 10**16
MAX_PROTECTION_YEARS = 100

_SHARED_KEYS: frozenset[str] = frozenset({"mode", "governing_date"})
_IP_DEDUCTION_ONLY_KEYS: frozenset[str] = frozenset(
    {
        "ip_category",
        "capital_expenditure_cents",
        "chargeable_profits_use_bps",
        "remaining_protection_years",
        "purchased_from_associate",
        "sale_and_leaseback",
        "s16ec5_end_user_safe_harbour_met",
        "used_principally_outside_hk_by_other",
        "subsequent_disposal_proceeds_cents",
        "prior_deductions_allowed_cents",
    }
)
_S21A_ONLY_KEYS: frozenset[str] = frozenset(
    {
        "deeming_head",
        "gross_royalty_cents",
        "entity_type",
        "recipient_is_associate",
        "ip_previously_owned_in_hk",
        "two_tiered_eligible",
    }
)
_ALLOWED_KEYS: frozenset[str] = _SHARED_KEYS | _IP_DEDUCTION_ONLY_KEYS | _S21A_ONLY_KEYS

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap112_ip_deductions_eval",
        "description": (
            "Evaluates Hong Kong Cap. 112 ss. 16E/16EA/16EB/16EC capital expenditure deductions for "
            "8 categories of intellectual property rights (100% write-off for patents/know-how; "
            "5-year straight-line or shorter remaining protection period for specified IPRs with "
            "2011-12-16 and 2018-06-29 cutoffs, anti-avoidance bars, and s. 16E(3)/16EB disposal "
            "clawback) and s. 21A(1)(a)/(b) royalty deeming rates under s. 15(1)(a)/(b)/(ba) "
            "(10% pre-2003-04-01, 30% standard, 100% associate with prior HK ownership; "
            "16.5%/8.25% corporate and 15%/7.5% unincorporated profits tax rates)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": "Evaluation mode: 'ip_capital_deduction' (ss. 16E-16EC) or 's21a_royalty_deeming' (s. 21A).",
                },
                "governing_date": {
                    "type": "string",
                    "description": "Canonical ISO YYYY-MM-DD expenditure/disposal date (mode 1) or royalty accrual/receipt date (mode 2).",
                },
                "ip_category": {
                    "type": "string",
                    "enum": list(IP_CATEGORIES),
                    "description": "IP asset class (required in ip_capital_deduction mode).",
                },
                "capital_expenditure_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Capital expenditure incurred on purchase in HK cents (required in ip_capital_deduction mode).",
                },
                "chargeable_profits_use_bps": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10000,
                    "default": 10000,
                    "description": "Basis points of chargeable-profits use apportionment (0..10000, default 10000; s. 16E(2)/16EA).",
                },
                "remaining_protection_years": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_PROTECTION_YEARS,
                    "default": 5,
                    "description": "Remaining years in maximum period of protection incl. purchase year (1..100, default 5; s. 16EA(4)).",
                },
                "purchased_from_associate": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if purchased wholly or partly from an associate under s. 16EC(2)/(8) (default false).",
                },
                "sale_and_leaseback": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if acquired under a s. 16EC(4)(a) sale-and-leaseback or financing arrangement (default false).",
                },
                "s16ec5_end_user_safe_harbour_met": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if s. 16EC(5)/(6) end-user purchase and disclaimer safe harbour relieves s. 16EC(4)(a) (default false).",
                },
                "used_principally_outside_hk_by_other": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if used wholly or principally outside HK by another person under licence (s. 16EC(4)(b); default false).",
                },
                "subsequent_disposal_proceeds_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Proceeds of subsequent sale or disposal in HK cents (s. 16E(3)/16EB; default 0).",
                },
                "prior_deductions_allowed_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "default": 0,
                    "description": "Total prior deductions allowed in HK cents capping s. 16E(3)/16EB clawback (default 0).",
                },
                "deeming_head": {
                    "type": "string",
                    "enum": list(DEEMING_HEADS),
                    "description": "Cap. 112 s. 15(1) charging head (required in s21a_royalty_deeming mode).",
                },
                "gross_royalty_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CENTS_BOUND,
                    "description": "Gross royalty or licence sum in HK cents (required in s21a_royalty_deeming mode).",
                },
                "entity_type": {
                    "type": "string",
                    "enum": list(ENTITY_TYPES),
                    "default": "corporation",
                    "description": "Recipient entity type for profits tax rates (default 'corporation').",
                },
                "recipient_is_associate": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if royalty recipient is an associate of the payer under s. 21A(3) (default false).",
                },
                "ip_previously_owned_in_hk": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if IP was ever owned wholly or partly by a person carrying on business in HK (default false).",
                },
                "two_tiered_eligible": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if recipient qualifies for two-tiered profits tax rates from YoA 2018/19 (default false).",
                },
            },
            "required": ["mode", "governing_date"],
            "additionalProperties": False,
        },
    }
]


def _eval_ip_capital_deduction(arguments: dict[str, Any], gov_iso: str, params: dict[str, Any]) -> dict[str, Any]:
    cross = sorted(set(arguments.keys()) & _S21A_ONLY_KEYS)
    if cross:
        raise ValueError(f"Field(s) not allowed in mode 'ip_capital_deduction': {', '.join(cross)}.")

    sec = params["s16e_s16ea_deduction"]
    bps_denom = int(params["bps_denominator"])
    s16e_cats = tuple(sec["s16e_categories"])
    s16ea_orig_cats = tuple(sec["s16ea_original_categories"])
    s16ea_2018_cats = tuple(sec["s16ea_expanded_2018_categories"])
    orig_cutoff = str(sec["s16ea_original_sipr_effective_date"])
    exp_cutoff = str(sec["s16ea_expanded_sipr_effective_date"])
    s16e_years = int(sec["s16e_spread_years"])
    s16ea_std_years = int(sec["s16ea_standard_spread_years"])

    ip_cat = req_enum(arguments, "ip_category", IP_CATEGORIES)
    cap_exp = req_int(arguments, "capital_expenditure_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    use_bps = req_int(arguments, "chargeable_profits_use_bps", default=bps_denom, min_val=0, max_val=bps_denom)
    rem_years = req_int(arguments, "remaining_protection_years", default=s16ea_std_years, min_val=1, max_val=MAX_PROTECTION_YEARS)
    from_assoc = req_bool(arguments, "purchased_from_associate", default=False)
    sale_leaseback = req_bool(arguments, "sale_and_leaseback", default=False)
    safe_harbour = req_bool(arguments, "s16ec5_end_user_safe_harbour_met", default=False)
    offshore_other = req_bool(arguments, "used_principally_outside_hk_by_other", default=False)
    proceeds = req_int(arguments, "subsequent_disposal_proceeds_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)
    prior_allowed = req_int(arguments, "prior_deductions_allowed_cents", default=0, min_val=0, max_val=MAX_CENTS_BOUND)

    if ip_cat in s16e_cats:
        stat_section = "s.16E"
        category_in_force = True
    elif ip_cat in s16ea_orig_cats:
        stat_section = "s.16EA"
        category_in_force = gov_iso >= orig_cutoff
    elif ip_cat in s16ea_2018_cats:
        stat_section = "s.16EA"
        category_in_force = gov_iso >= exp_cutoff
    else:
        raise ValueError(f"Unsupported ip_category: {ip_cat!r}")

    leaseback_blocked = sale_leaseback and not safe_harbour
    anti_avoidance_disqualified = from_assoc or leaseback_blocked or offshore_other

    if not category_in_force:
        disq_reason = "not_yet_in_force"
    elif from_assoc:
        disq_reason = "s16ec2_associate_purchase"
    elif leaseback_blocked:
        disq_reason = "s16ec4a_sale_and_leaseback"
    elif offshore_other:
        disq_reason = "s16ec4b_offshore_licensee_use"
    else:
        disq_reason = "none"

    deduction_allowed = category_in_force and not anti_avoidance_disqualified
    qualifying = (cap_exp * use_bps) // bps_denom if deduction_allowed else 0
    if not deduction_allowed:
        spread_years = 0
        annual_base = 0
        remainder = 0
    elif stat_section == "s.16E":
        spread_years = s16e_years
        annual_base = qualifying // spread_years
        remainder = qualifying % spread_years
    else:
        spread_years = min(s16ea_std_years, rem_years)
        annual_base = qualifying // spread_years
        remainder = qualifying % spread_years

    clawback = min(proceeds, prior_allowed)
    cap_gain_excess = proceeds - clawback

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "mode": "ip_capital_deduction",
        "governing_date": gov_iso,
        "out_of_scope_note": str(params["out_of_scope_note"]),
        "ip_category": ip_cat,
        "statutory_section": stat_section,
        "category_in_force": category_in_force,
        "capital_expenditure_cents": cap_exp,
        "chargeable_profits_use_bps": use_bps,
        "remaining_protection_years": rem_years,
        "purchased_from_associate": from_assoc,
        "sale_and_leaseback": sale_leaseback,
        "s16ec5_end_user_safe_harbour_met": safe_harbour,
        "used_principally_outside_hk_by_other": offshore_other,
        "anti_avoidance_disqualified": anti_avoidance_disqualified,
        "disqualification_reason": disq_reason,
        "deduction_allowed": deduction_allowed,
        "qualifying_expenditure_cents": qualifying,
        "spread_years": spread_years,
        "annual_base_deduction_cents": annual_base,
        "remainder_cents": remainder,
        "total_deductible_over_schedule_cents": qualifying,
        "subsequent_disposal_proceeds_cents": proceeds,
        "prior_deductions_allowed_cents": prior_allowed,
        "clawback_trading_receipt_cents": clawback,
        "capital_gain_excess_cents": cap_gain_excess,
        "lean_theorems": list(IP_DEDUCTION_LEAN_THEOREMS),
    }


def _eval_s21a_royalty_deeming(arguments: dict[str, Any], gov_iso: str, params: dict[str, Any]) -> dict[str, Any]:
    cross = sorted(set(arguments.keys()) & _IP_DEDUCTION_ONLY_KEYS)
    if cross:
        raise ValueError(f"Field(s) not allowed in mode 's21a_royalty_deeming': {', '.join(cross)}.")

    sec = params["s21a_royalty_deeming"]
    bps_denom = int(params["bps_denominator"])
    ba_cutoff = str(sec["s15_1_ba_effective_date"])
    s21a_2003_cutoff = str(sec["s21a_30pct_effective_date"])
    two_tier_cutoff = str(sec["two_tiered_effective_date"])
    pre2003_bps = int(sec["pre_2003_standard_deemed_bps"])
    std_deemed_bps = int(sec["standard_deemed_bps"])
    assoc_deemed_bps = int(sec["associate_prior_hk_deemed_bps"])
    tier1_cap = int(sec["two_tiered_first_band_cap_cents"])

    head = req_enum(arguments, "deeming_head", DEEMING_HEADS)
    gross = req_int(arguments, "gross_royalty_cents", min_val=0, max_val=MAX_CENTS_BOUND)
    entity = req_enum(arguments, "entity_type", ENTITY_TYPES, default="corporation")
    is_assoc = req_bool(arguments, "recipient_is_associate", default=False)
    prior_hk = req_bool(arguments, "ip_previously_owned_in_hk", default=False)
    two_tier_elig = req_bool(arguments, "two_tiered_eligible", default=False)

    if entity == "corporation":
        std_rate_bps = int(sec["corporation_standard_rate_bps"])
        tier1_rate_bps = int(sec["corporation_first_tier_rate_bps"])
    else:
        std_rate_bps = int(sec["unincorporated_standard_rate_bps"])
        tier1_rate_bps = int(sec["unincorporated_first_tier_rate_bps"])

    head_in_force = True if head != "s15_1_ba_ip_used_outside_hk_deductible" else gov_iso >= ba_cutoff
    two_tier_in_force = gov_iso >= two_tier_cutoff
    two_tier_applied = head_in_force and two_tier_elig and two_tier_in_force
    triggered_100 = head_in_force and is_assoc and prior_hk

    if not head_in_force:
        basis_code = "s15_1_ba_not_yet_in_force"
        deemed_bps = 0
    elif triggered_100:
        basis_code = "s21a_1_a_100pct_associate_prior_hk_owner"
        deemed_bps = assoc_deemed_bps
    elif gov_iso >= s21a_2003_cutoff:
        basis_code = "s21a_1_b_30pct_standard"
        deemed_bps = std_deemed_bps
    else:
        basis_code = "s21a_1_b_10pct_pre_2003"
        deemed_bps = pre2003_bps

    deemed_profits = (gross * deemed_bps) // bps_denom
    if two_tier_applied:
        tier1_profits = min(deemed_profits, tier1_cap)
        tier2_profits = deemed_profits - tier1_profits
        tax_payable = (tier1_profits * tier1_rate_bps) // bps_denom + (tier2_profits * std_rate_bps) // bps_denom
    else:
        tax_payable = (deemed_profits * std_rate_bps) // bps_denom

    eff_gross_bps = (tax_payable * bps_denom) // gross if gross > 0 else 0
    net_royalty = gross - tax_payable

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "mode": "s21a_royalty_deeming",
        "governing_date": gov_iso,
        "out_of_scope_note": str(params["out_of_scope_note"]),
        "deeming_head": head,
        "head_in_force": head_in_force,
        "gross_royalty_cents": gross,
        "entity_type": entity,
        "recipient_is_associate": is_assoc,
        "ip_previously_owned_in_hk": prior_hk,
        "two_tiered_eligible": two_tier_elig,
        "two_tiered_in_force": two_tier_in_force,
        "two_tiered_applied": two_tier_applied,
        "s21a_100pct_triggered": triggered_100,
        "s21a_basis_code": basis_code,
        "deemed_profit_ratio_bps": deemed_bps,
        "deemed_assessable_profits_cents": deemed_profits,
        "standard_tax_rate_bps": std_rate_bps,
        "first_tier_tax_rate_bps": tier1_rate_bps,
        "first_tier_cap_cents": tier1_cap,
        "tax_payable_cents": tax_payable,
        "effective_gross_tax_rate_bps": eff_gross_bps,
        "net_royalty_after_tax_cents": net_royalty,
        "lean_theorems": list(S21A_LEAN_THEOREMS),
    }


def eval_cap112_ip_deductions(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be a JSON object.")
    unknown = sorted(set(arguments.keys()) - _ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unsupported argument(s): {', '.join(unknown)}.")
    null_keys = sorted(k for k, v in arguments.items() if v is None)
    if null_keys:
        raise ValueError(f"Explicit null is not allowed for field(s): {', '.join(null_keys)}.")

    mode = req_enum(arguments, "mode", MODES)
    gov_dt = req_iso_date(arguments.get("governing_date"), "governing_date")
    gov_iso = gov_dt.isoformat()
    params = load_fact_json(FACT_FILE)

    if mode == "ip_capital_deduction":
        res = _eval_ip_capital_deduction(arguments, gov_iso, params)
    else:
        res = _eval_s21a_royalty_deeming(arguments, gov_iso, params)

    res["fact_provenance"] = [fact_pin_for(FACT_FILE)]
    return apply_schedule_coverage_guard(
        res,
        fact_file=FACT_FILE,
        governing_date=gov_iso,
        schedule_label="Cap. 112 ss. 16E/16EA/16EC & s. 21A profits tax rates schedule",
    )


HANDLERS = {
    "hk_cap112_ip_deductions_eval": eval_cap112_ip_deductions,
}
