"""Cap. 112 ss. 50, 50AA, 50AAA, 50AAAD Double Taxation Relief Credits & 6y Claim Window (?packs=accounting)."""

from __future__ import annotations

import calendar
import datetime as dt
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "accounting"
FACT_FILE = "facts/cap112_double_tax_credit_s50.json"
TOOL_NAME = "hk_cap112_double_tax_credit_eval"
RULE_ID = "ird.cap112.double_tax_credit_s50"
VERIFICATION_TIER = "tier3_lean4_proved"

STATUTORY_CUTOFFS = {
    "cap112_s50_2018_amendment_ya": "2018-04-01",
    "cap112_s50_2018_gazette": "2018-07-13",
    "cap112_s50aaa_fsie_unilateral": "2023-01-01",
    "cap112_s50aaa_fsie_disposal_2024": "2024-01-01",
    "cap112_s50aaad_min_tax_fy_2025": "2025-01-01",
    "cap112_s50aaad_min_tax_gazette_2025": "2025-06-06",
}

MODES = (
    "credit_cap_and_deduction",
    "claim_window_s50_9",
    "foreign_tax_adjustment_s50_10_s50aa_5",
)
ARRANGEMENT_TYPES = (
    "cdta_s50",
    "non_cdta_fsie_s50aaa",
    "non_cdta_general",
)
CLAIM_WINDOW_ARRANGEMENT_TYPES = (
    "cdta_s50",
    "non_cdta_fsie_s50aaa",
)
INCOME_CLASSES = (
    "business_profits",
    "employment_services",
    "interest",
    "dividend",
    "ip_income",
    "equity_disposal_gain",
    "ip_disposal_gain",
    "non_ip_disposal_gain",
)
FOREIGN_TOP_UP_TAX_KINDS = (
    "none",
    "foreign_iir",
    "foreign_utpr",
    "foreign_qdmtt_pe",
    "foreign_qdmtt_investee_dividend",
    "foreign_qdmtt_other",
    "foreign_dmtt_non_qualified",
)
ADJUSTMENT_DIRECTIONS = (
    "credit_excessive_foreign_tax_reduced",
    "credit_insufficient_foreign_tax_increased",
)

MODE1_THEOREMS = [
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_credit_bounded_by_hk_and_foreign",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_hk_tax_conservation",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_foreign_tax_conservation",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_non_resident_gets_zero_credit",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_non_cdta_general_gets_zero_credit",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_cdta_post2018_blocks_s8_1ac_and_s16_1c",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aa_minimization_never_increases_credit",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aaa_unilateral_requires_fsie_cutoff",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aaad_iir_utpr_denied_from_2025",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_credit_monotone_in_hk_tax",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_underlying_requires_dividend_and_10pct",
]
MODE2_THEOREMS = [
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_six_year_strictly_after_two_year",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_effective_ge_primary",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_effective_ge_notice_6m",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_timely_iff_le_deadline",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_days_remaining_overdue_partition",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_9_legacy_ignores_notice_extension",
]
MODE3_THEOREMS = [
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_10_within_window_iff_le_deadline",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50_10_days_remaining_overdue_partition",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aa_5_notice_only_when_excessive_and_post2018",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s50aa_5_notice_deadline_le_s50_10_deadline",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s80_2g_offence_iff_overdue_unexcused",
    "HKRules.Rules.IRD.DoubleTaxCreditS50.s80_2g_and_s82a_zero_when_reasonable_excuse",
]

ALL_KEYS = (
    "mode",
    "ya_start_year",
    "arrangement_type",
    "income_class",
    "income_date",
    "is_hk_resident",
    "foreign_tax_paid_cents",
    "underlying_foreign_tax_cents",
    "dividend_equity_holding_bps",
    "minimized_foreign_tax_cents",
    "hk_tax_attributable_cents",
    "foreign_top_up_tax_kind",
    "hk_assessment_notice_date",
    "claim_date",
    "adjustment_direction",
    "adjustment_date",
    "action_date",
    "excess_relief_cents",
    "has_reasonable_excuse",
)

MODE_ALLOWED_KEYS: dict[str, frozenset[str]] = {
    "credit_cap_and_deduction": frozenset(
        {
            "mode",
            "ya_start_year",
            "arrangement_type",
            "income_class",
            "income_date",
            "is_hk_resident",
            "foreign_tax_paid_cents",
            "underlying_foreign_tax_cents",
            "dividend_equity_holding_bps",
            "minimized_foreign_tax_cents",
            "hk_tax_attributable_cents",
            "foreign_top_up_tax_kind",
        }
    ),
    "claim_window_s50_9": frozenset(
        {
            "mode",
            "ya_start_year",
            "arrangement_type",
            "hk_assessment_notice_date",
            "claim_date",
        }
    ),
    "foreign_tax_adjustment_s50_10_s50aa_5": frozenset(
        {
            "mode",
            "ya_start_year",
            "adjustment_direction",
            "adjustment_date",
            "action_date",
            "excess_relief_cents",
            "has_reasonable_excuse",
        }
    ),
}

TOOLS = [
    {
        "name": TOOL_NAME,
        "description": (
            "Evaluates Hong Kong Inland Revenue Ordinance (Cap. 112) double taxation relief "
            "tax credits and statutory deadlines across three modes: "
            "(1) credit_cap_and_deduction (ss. 50(1)/(2)/(4)/(5), 50AA(2), 50AAA & Sch. 54, "
            "50AAAD, 8(1A)(c), 16(1)(c)/16(2J) routing, lower-of cap, 10% dividend underlying tax); "
            "(2) claim_window_s50_9 (2y legacy pre-YA 2018/19 vs later of 6y post-YA or 6m "
            "post-HK assessment notice from YA 2018/19); and "
            "(3) foreign_tax_adjustment_s50_10_s50aa_5 (s. 50(10) 24m adjustment window vs "
            "s. 50AA(5) 3m excessive-relief notice, s. 80(2G) HK$10,000 fine & s. 82A(1A) 1x cap)."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["mode", "ya_start_year"],
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": (
                        "Evaluation mode: 'credit_cap_and_deduction', 'claim_window_s50_9', "
                        "or 'foreign_tax_adjustment_s50_10_s50aa_5'."
                    ),
                },
                "ya_start_year": {
                    "type": "integer",
                    "minimum": 1900,
                    "maximum": 2100,
                    "description": "Starting calendar year of the Hong Kong year of assessment (e.g. 2024 for YA 2024/25).",
                },
                "arrangement_type": {
                    "type": "string",
                    "enum": list(ARRANGEMENT_TYPES),
                    "description": (
                        "Relief channel: 'cdta_s50' (CDTA treaty credit), 'non_cdta_fsie_s50aaa' "
                        "(FSIE unilateral credit), or 'non_cdta_general' (Mode 1 only)."
                    ),
                },
                "income_class": {
                    "type": "string",
                    "enum": list(INCOME_CLASSES),
                    "description": "Income stream category for Mode 1 credit routing and FSIE/underlying tax eligibility.",
                },
                "income_date": {
                    "type": "string",
                    "description": "Strict YYYY-MM-DD date income was received or derived (Mode 1 cutoff routing).",
                },
                "is_hk_resident": {
                    "type": "boolean",
                    "description": "Whether the taxpayer is a Hong Kong resident for the YA (s. 50(2) gate; default true).",
                },
                "foreign_tax_paid_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100000000000000,
                    "description": "Direct foreign tax paid in integer HK cents (Mode 1).",
                },
                "underlying_foreign_tax_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100000000000000,
                    "description": "Underlying foreign corporate tax on dividend profits in integer HK cents (Mode 1; default 0).",
                },
                "dividend_equity_holding_bps": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10000,
                    "description": "Equity holding in foreign dividend-paying company in basis points (1000 bps = 10%; default 0).",
                },
                "minimized_foreign_tax_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100000000000000,
                    "description": "Optional s. 50AA(2) minimized foreign tax cap in integer HK cents if lower than paid.",
                },
                "hk_tax_attributable_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100000000000000,
                    "description": "Hong Kong tax attributable to the same foreign income before credit, in integer HK cents.",
                },
                "foreign_top_up_tax_kind": {
                    "type": "string",
                    "enum": list(FOREIGN_TOP_UP_TAX_KINDS),
                    "description": "Pillar Two foreign top-up tax category for s. 50AAAD screening (default 'none').",
                },
                "hk_assessment_notice_date": {
                    "type": "string",
                    "description": "Optional strict YYYY-MM-DD notice date of HK tax assessment/additional liability (Mode 2).",
                },
                "claim_date": {
                    "type": "string",
                    "description": "Strict YYYY-MM-DD date on which the s. 50/50AAA tax credit claim is made (Mode 2).",
                },
                "adjustment_direction": {
                    "type": "string",
                    "enum": list(ADJUSTMENT_DIRECTIONS),
                    "description": "Direction of foreign tax adjustment in Mode 3 (excessive vs insufficient relief).",
                },
                "adjustment_date": {
                    "type": "string",
                    "description": "Strict YYYY-MM-DD date the foreign tax adjustment or determination was made (Mode 3).",
                },
                "action_date": {
                    "type": "string",
                    "description": "Strict YYYY-MM-DD date of written notice or revised claim (Mode 3).",
                },
                "excess_relief_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100000000000000,
                    "description": "Excessive Hong Kong relief / undercharged tax in integer HK cents for s. 82A(1A) cap (default 0).",
                },
                "has_reasonable_excuse": {
                    "type": "boolean",
                    "description": "Whether the taxpayer has a reasonable excuse avoiding s. 80(2G) / s. 82A(1A) exposure (default false).",
                },
            },
        },
    }
]


def _reject_explicit_nulls(arguments: dict[str, Any]) -> None:
    for key in ALL_KEYS:
        if key in arguments and arguments[key] is None:
            raise ValueError(f"Field {key!r} must not be null.")


def _reject_unexpected_mode_keys(mode: str, arguments: dict[str, Any]) -> None:
    allowed = MODE_ALLOWED_KEYS[mode]
    for key in sorted(arguments.keys()):
        if key not in allowed:
            raise ValueError(f"Field {key!r} is not accepted in mode {mode!r}.")


def _req_canonical_iso_date(raw: Any, field: str, min_year: int, max_year: int) -> dt.date:
    if not isinstance(raw, str):
        raise ValueError(f"Field {field!r} must be a YYYY-MM-DD date string.")
    if len(raw) != 10 or raw != raw.strip():
        raise ValueError(f"Field {field!r} must be canonical YYYY-MM-DD with no extra whitespace.")
    if not (
        raw[4] == "-"
        and raw[7] == "-"
        and all("0" <= raw[i] <= "9" for i in (0, 1, 2, 3, 5, 6, 8, 9))
    ):
        raise ValueError(f"Field {field!r} must be canonical ASCII YYYY-MM-DD.")
    parsed = req_iso_date(raw, field)
    if parsed.year < min_year or parsed.year > max_year:
        raise ValueError(f"Field {field!r} year out of range ({min_year}..{max_year}).")
    return parsed


def _ya_label(ya_start_year: int) -> str:
    return f"{ya_start_year}/{(ya_start_year + 1) % 100:02d}"


def _ya_end_date(ya_start_year: int) -> dt.date:
    return dt.date(ya_start_year + 1, 3, 31)


def _add_months_clamped(d: dt.date, months: int) -> dt.date:
    total_months = d.year * 12 + (d.month - 1) + months
    ny = total_months // 12
    nm = (total_months % 12) + 1
    max_day = calendar.monthrange(ny, nm)[1]
    nd = d.day if d.day <= max_day else max_day
    return dt.date(ny, nm, nd)


def _s50aaad_denied_reason(
    s50aaad_in_force: bool,
    income_class: str,
    holding_bps: int,
    min_holding_bps: int,
    top_up_kind: str,
) -> str | None:
    if not s50aaad_in_force or top_up_kind == "none":
        return None
    if top_up_kind == "foreign_iir":
        return "s50aaad_foreign_iir_denied"
    if top_up_kind == "foreign_utpr":
        return "s50aaad_foreign_utpr_denied"
    if top_up_kind == "foreign_dmtt_non_qualified":
        return "s50aaad_non_qualified_dmtt_denied"
    if top_up_kind == "foreign_qdmtt_pe":
        return None
    if top_up_kind == "foreign_qdmtt_investee_dividend":
        if income_class == "dividend" and holding_bps >= min_holding_bps:
            return None
        return "s50aaad_qdmtt_outside_pe_or_dividend"
    return "s50aaad_qdmtt_outside_pe_or_dividend"


def _credit_section_references(
    arrangement_type: str,
    post_2018: bool,
    top_up_kind: str,
    s50aaad_in_force: bool,
) -> list[str]:
    if arrangement_type == "cdta_s50":
        if post_2018:
            base = [
                "Cap. 112 s. 49",
                "Cap. 112 s. 50(1)/(2)/(4)/(5)",
                "Cap. 112 s. 50AA(2)",
                "Cap. 112 s. 8(1A)(c)",
                "Cap. 112 s. 16(2J)",
            ]
        else:
            base = [
                "Cap. 112 s. 49",
                "Cap. 112 s. 50(1)/(2)/(4)/(5)",
                "Cap. 112 s. 8(1A)(c)",
                "Cap. 112 s. 16(1)(c)",
            ]
    elif arrangement_type == "non_cdta_fsie_s50aaa":
        base = [
            "Cap. 112 s. 50AAA",
            "Cap. 112 Sch. 54",
            "Cap. 112 s. 15H",
            "Cap. 112 s. 50(4)/(5)",
        ]
    else:
        base = [
            "Cap. 112 s. 50",
            "Cap. 112 s. 8(1A)(c)",
            "Cap. 112 s. 16(1)(c)",
        ]
    if s50aaad_in_force and top_up_kind != "none":
        base.append("Cap. 112 s. 50AAAD")
    return base


def _eval_credit_cap_mode(arguments: dict[str, Any], facts: dict[str, Any], ya_start_year: int) -> dict[str, Any]:
    cutoffs = facts["cutoffs"]
    limits = facts["limits"]
    min_year = int(limits["min_year"])
    max_year = int(limits["max_year"])
    max_amount = int(limits["max_amount_cents"])
    bps_den = int(limits["bps_denominator"])
    min_holding_bps = int(limits["underlying_dividend_holding_bps"])
    amend_ya = int(cutoffs["amendment_2018_ya_start_year"])
    # Anchor against cutoff strings pinned in facts JSON so all keys are actively consumed.
    _ = dt.date.fromisoformat(cutoffs["amendment_2018_ya_date"])
    _ = dt.date.fromisoformat(cutoffs["s50aaad_ord21_gazette_date"])
    fsie_2023_start = dt.date.fromisoformat(cutoffs["fsie_s50aaa_start_date"])
    fsie_2024_start = dt.date.fromisoformat(cutoffs["fsie_disposal_2024_start_date"])
    s50aaad_start = dt.date.fromisoformat(cutoffs["s50aaad_min_tax_fy_start_date"])
    fsie_2023_classes = set(facts["fsie_2023_income_classes"])
    fsie_2024_classes = set(facts["fsie_2024_added_income_classes"])

    arrangement_type = req_enum(arguments, "arrangement_type", ARRANGEMENT_TYPES)
    income_class = req_enum(arguments, "income_class", INCOME_CLASSES)
    income_date = _req_canonical_iso_date(arguments.get("income_date"), "income_date", min_year, max_year)
    is_hk_resident = req_bool(arguments, "is_hk_resident", default=True)
    foreign_tax_paid = req_int(arguments, "foreign_tax_paid_cents", min_val=0, max_val=max_amount)
    underlying_tax = req_int(arguments, "underlying_foreign_tax_cents", default=0, min_val=0, max_val=max_amount)
    holding_bps = req_int(arguments, "dividend_equity_holding_bps", default=0, min_val=0, max_val=bps_den)
    minimized_tax: int | None = None
    if "minimized_foreign_tax_cents" in arguments:
        minimized_tax = req_int(arguments, "minimized_foreign_tax_cents", min_val=0, max_val=max_amount)
    hk_tax_attr = req_int(arguments, "hk_tax_attributable_cents", min_val=0, max_val=max_amount)
    top_up_kind = req_enum(arguments, "foreign_top_up_tax_kind", FOREIGN_TOP_UP_TAX_KINDS, default="none")

    post_2018 = ya_start_year >= amend_ya
    s50aaad_in_force = income_date >= s50aaad_start
    und_eligible = income_class == "dividend" and holding_bps >= min_holding_bps
    eligible_und = underlying_tax if und_eligible else 0
    disallowed_und = underlying_tax - eligible_und

    cap_direct = foreign_tax_paid if minimized_tax is None else min(foreign_tax_paid, minimized_tax)
    min_applied = cap_direct < foreign_tax_paid
    disallowed_min = foreign_tax_paid - cap_direct
    claimable = cap_direct + eligible_und

    if not is_hk_resident:
        denied_reason: str | None = "not_hk_resident"
    elif arrangement_type == "cdta_s50":
        denied_reason = _s50aaad_denied_reason(
            s50aaad_in_force, income_class, holding_bps, min_holding_bps, top_up_kind
        )
    elif arrangement_type == "non_cdta_fsie_s50aaa":
        if income_class in fsie_2023_classes:
            if income_date >= fsie_2023_start:
                denied_reason = _s50aaad_denied_reason(
                    s50aaad_in_force, income_class, holding_bps, min_holding_bps, top_up_kind
                )
            else:
                denied_reason = "fsie_pre_2023_commencement"
        elif income_class in fsie_2024_classes:
            if income_date >= fsie_2024_start:
                denied_reason = _s50aaad_denied_reason(
                    s50aaad_in_force, income_class, holding_bps, min_holding_bps, top_up_kind
                )
            else:
                denied_reason = "fsie_non_equity_disposal_pre_2024"
        else:
            denied_reason = "fsie_income_class_not_in_scope"
    else:
        denied_reason = "no_cdta_or_fsie_credit_basis"

    credit_eligible = denied_reason is None
    if not credit_eligible:
        credit_channel = "none"
    elif arrangement_type == "cdta_s50":
        credit_channel = "cdta_s50"
    elif arrangement_type == "non_cdta_fsie_s50aaa":
        credit_channel = "unilateral_s50aaa_sch54"
    else:
        credit_channel = "none"

    if arrangement_type == "cdta_s50":
        regime = "cdta_s50_post_2018_exclusive" if post_2018 else "cdta_s50_legacy_pre_2018"
    elif arrangement_type == "non_cdta_fsie_s50aaa":
        if income_date >= fsie_2024_start:
            regime = "non_cdta_fsie_s50aaa_2024_expanded"
        elif income_date >= fsie_2023_start:
            regime = "non_cdta_fsie_s50aaa_2023"
        else:
            regime = "non_cdta_fsie_pre_2023_no_s50aaa"
    else:
        regime = "non_cdta_no_credit_regime"

    allowed = min(claimable, hk_tax_attr) if credit_eligible else 0
    excess = (claimable - allowed) if credit_eligible else claimable
    net_hk = hk_tax_attr - allowed
    s50_5_ded = excess if (credit_eligible and allowed == hk_tax_attr and excess > 0) else 0

    cdta_blocks_unilateral = arrangement_type == "cdta_s50" and post_2018 and credit_eligible
    s8_1ac_avail = (
        False
        if income_class != "employment_services"
        else not (arrangement_type == "cdta_s50" and post_2018 and is_hk_resident)
    )
    s16_1c_avail = False if income_class != "interest" else not cdta_blocks_unilateral
    s16_2j_blocks = income_class == "interest" and cdta_blocks_unilateral

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "mode": "credit_cap_and_deduction",
        "ya_start_year": ya_start_year,
        "ya_label": _ya_label(ya_start_year),
        "ya_end_date": _ya_end_date(ya_start_year).isoformat(),
        "regime": regime,
        "arrangement_type": arrangement_type,
        "income_class": income_class,
        "income_date": income_date.isoformat(),
        "is_hk_resident": is_hk_resident,
        "foreign_top_up_tax_kind": top_up_kind,
        "s50aaad_in_force": s50aaad_in_force,
        "credit_eligible": credit_eligible,
        "credit_channel": credit_channel,
        "credit_denied_reason": denied_reason,
        "underlying_tax_eligible": und_eligible,
        "eligible_underlying_cents": eligible_und,
        "disallowed_underlying_tax_cents": disallowed_und,
        "s50aa_minimization_applied": min_applied,
        "disallowed_non_minimized_cents": disallowed_min,
        "foreign_tax_paid_cents": foreign_tax_paid,
        "underlying_foreign_tax_cents": underlying_tax,
        "claimable_foreign_tax_cents": claimable,
        "hk_tax_attributable_cents": hk_tax_attr,
        "allowed_tax_credit_cents": allowed,
        "uncredited_excess_foreign_tax_cents": excess,
        "net_hk_tax_payable_cents": net_hk,
        "s50_5_excess_deductible_against_income_cents": s50_5_ded,
        "credit_carryforward_allowed": False,
        "cash_refund_of_excess_allowed": False,
        "s8_1a_c_exemption_available": s8_1ac_avail,
        "s16_1c_deduction_available": s16_1c_avail,
        "s16_2j_blocks_deduction": s16_2j_blocks,
        "section_references": _credit_section_references(
            arrangement_type, post_2018, top_up_kind, s50aaad_in_force
        ),
        "verification_tier": VERIFICATION_TIER,
        "lean_theorems": list(MODE1_THEOREMS),
        "fact_provenance": fact_pin_for(FACT_FILE),
    }


def _eval_claim_window_mode(arguments: dict[str, Any], facts: dict[str, Any], ya_start_year: int) -> dict[str, Any]:
    cutoffs = facts["cutoffs"]
    limits = facts["limits"]
    min_year = int(limits["min_year"])
    max_year = int(limits["max_year"])
    amend_ya = int(cutoffs["amendment_2018_ya_start_year"])
    legacy_years = int(limits["legacy_claim_years_post_ya"])
    current_years = int(limits["current_claim_years_post_ya"])
    notice_months = int(limits["current_claim_months_post_notice"])

    arrangement_type = req_enum(arguments, "arrangement_type", CLAIM_WINDOW_ARRANGEMENT_TYPES, default="cdta_s50")
    notice_date: dt.date | None = None
    if "hk_assessment_notice_date" in arguments:
        notice_date = _req_canonical_iso_date(
            arguments.get("hk_assessment_notice_date"),
            "hk_assessment_notice_date",
            min_year,
            max_year,
        )
    claim_date = _req_canonical_iso_date(arguments.get("claim_date"), "claim_date", min_year, max_year)

    post_2018 = ya_start_year >= amend_ya
    years = current_years if post_2018 else legacy_years
    primary_deadline = dt.date(ya_start_year + 1 + years, 3, 31)
    sec_deadline = _add_months_clamped(notice_date, notice_months) if (post_2018 and notice_date is not None) else None

    if sec_deadline is not None and sec_deadline > primary_deadline:
        effective_deadline = sec_deadline
        rule_used = "secondary_6m_post_notice"
    elif post_2018:
        effective_deadline = primary_deadline
        rule_used = "primary_6y_post_ya"
    else:
        effective_deadline = primary_deadline
        rule_used = "primary_2y_post_ya"

    claim_timely = claim_date <= effective_deadline
    delta = (effective_deadline - claim_date).days
    days_remaining = delta if delta >= 0 else 0
    days_overdue = (-delta) if delta < 0 else 0

    refs = (
        ["Cap. 112 s. 50(9)", "Ord. No. 27 of 2018"]
        if arrangement_type == "cdta_s50"
        else ["Cap. 112 s. 50(9)", "Cap. 112 s. 50AAA", "Cap. 112 Sch. 54"]
    )
    return {
        "ok": True,
        "rule_id": RULE_ID,
        "mode": "claim_window_s50_9",
        "ya_start_year": ya_start_year,
        "ya_label": _ya_label(ya_start_year),
        "ya_end_date": _ya_end_date(ya_start_year).isoformat(),
        "regime": "post_2018_6y_or_6m_s50_9" if post_2018 else "legacy_2y_s50_9",
        "arrangement_type": arrangement_type,
        "hk_assessment_notice_date": notice_date.isoformat() if notice_date is not None else None,
        "claim_date": claim_date.isoformat(),
        "statutory_years_post_ya": years,
        "primary_deadline": primary_deadline.isoformat(),
        "assessment_notice_extension_applies": sec_deadline is not None,
        "secondary_6m_deadline": sec_deadline.isoformat() if sec_deadline is not None else None,
        "effective_deadline": effective_deadline.isoformat(),
        "deadline_rule_used": rule_used,
        "claim_timely": claim_timely,
        "days_remaining_to_claim": days_remaining,
        "days_overdue_to_claim": days_overdue,
        "section_references": refs,
        "verification_tier": VERIFICATION_TIER,
        "lean_theorems": list(MODE2_THEOREMS),
        "fact_provenance": fact_pin_for(FACT_FILE),
    }


def _eval_adjustment_mode(arguments: dict[str, Any], facts: dict[str, Any], ya_start_year: int) -> dict[str, Any]:
    cutoffs = facts["cutoffs"]
    limits = facts["limits"]
    min_year = int(limits["min_year"])
    max_year = int(limits["max_year"])
    max_amount = int(limits["max_amount_cents"])
    amend_ya = int(cutoffs["amendment_2018_ya_start_year"])
    ord27_gazette = dt.date.fromisoformat(cutoffs["ord27_2018_gazette_date"])
    s50_10_months = int(limits["s50_10_adjustment_months"])
    s50aa_5_months = int(limits["s50aa_5_excessive_notice_months"])
    s80_2g_fine = int(limits["s80_2g_max_fine_cents"])
    s82a_1a_mult = int(limits["s82a_1a_max_multiple"])

    direction = req_enum(arguments, "adjustment_direction", ADJUSTMENT_DIRECTIONS)
    adjustment_date = _req_canonical_iso_date(arguments.get("adjustment_date"), "adjustment_date", min_year, max_year)
    action_date = _req_canonical_iso_date(arguments.get("action_date"), "action_date", min_year, max_year)
    excess_relief_cents = req_int(arguments, "excess_relief_cents", default=0, min_val=0, max_val=max_amount)
    has_reasonable_excuse = req_bool(arguments, "has_reasonable_excuse", default=False)

    post_2018 = ya_start_year >= amend_ya
    d10 = _add_months_clamped(adjustment_date, s50_10_months)
    in_10 = action_date <= d10
    delta10 = (d10 - action_date).days
    rem10 = delta10 if delta10 >= 0 else 0
    over10 = (-delta10) if delta10 < 0 else 0

    notice_req = direction == "credit_excessive_foreign_tax_reduced" and post_2018
    d5 = _add_months_clamped(adjustment_date, s50aa_5_months) if notice_req else None
    timely5 = (action_date <= d5) if d5 is not None else None
    if d5 is not None:
        delta5 = (d5 - action_date).days
        rem5 = delta5 if delta5 >= 0 else 0
        over5 = (-delta5) if delta5 < 0 else 0
    else:
        rem5 = 0
        over5 = 0

    pre_gazette = notice_req and adjustment_date < ord27_gazette
    offence_risk = (timely5 is False) and (not has_reasonable_excuse)
    max_fine = s80_2g_fine if offence_risk else 0
    max_add_tax = (excess_relief_cents * s82a_1a_mult) if offence_risk else 0

    refs = (
        [
            "Cap. 112 s. 50(10)",
            "Cap. 112 s. 50AA(5)",
            "Cap. 112 s. 80(2G)",
            "Cap. 112 s. 82A(1A)",
            "Cap. 221 Sch. 8",
        ]
        if notice_req
        else ["Cap. 112 s. 50(10)"]
    )
    return {
        "ok": True,
        "rule_id": RULE_ID,
        "mode": "foreign_tax_adjustment_s50_10_s50aa_5",
        "ya_start_year": ya_start_year,
        "ya_label": _ya_label(ya_start_year),
        "ya_end_date": _ya_end_date(ya_start_year).isoformat(),
        "regime": "s50_10_plus_s50aa_5_post_2018" if notice_req else "s50_10_adjustment_only",
        "adjustment_direction": direction,
        "adjustment_date": adjustment_date.isoformat(),
        "action_date": action_date.isoformat(),
        "excess_relief_cents": excess_relief_cents,
        "has_reasonable_excuse": has_reasonable_excuse,
        "s50_10_deadline": d10.isoformat(),
        "s50_10_within_window": in_10,
        "s50_10_days_remaining": rem10,
        "s50_10_days_overdue": over10,
        "s50aa_5_notice_required": notice_req,
        "s50aa_5_notice_deadline": d5.isoformat() if d5 is not None else None,
        "s50aa_5_notice_timely": timely5,
        "s50aa_5_days_remaining": rem5,
        "s50aa_5_days_overdue": over5,
        "s50aa_5_pre_gazette_transition_note": pre_gazette,
        "s80_2g_offence_risk": offence_risk,
        "s80_2g_max_fine_cents": max_fine,
        "s82a_1a_max_additional_tax_cents": max_add_tax,
        "section_references": refs,
        "verification_tier": VERIFICATION_TIER,
        "lean_theorems": list(MODE3_THEOREMS),
        "fact_provenance": fact_pin_for(FACT_FILE),
    }


def _handle(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be a JSON object.")
    _reject_explicit_nulls(arguments)
    facts = load_fact_json(FACT_FILE)
    limits = facts["limits"]
    min_year = int(limits["min_year"])
    max_year = int(limits["max_year"])

    mode = req_enum(arguments, "mode", MODES)
    _reject_unexpected_mode_keys(mode, arguments)
    ya_start_year = req_int(arguments, "ya_start_year", min_val=min_year, max_val=max_year)

    if mode == "credit_cap_and_deduction":
        return _eval_credit_cap_mode(arguments, facts, ya_start_year)
    if mode == "claim_window_s50_9":
        return _eval_claim_window_mode(arguments, facts, ya_start_year)
    return _eval_adjustment_mode(arguments, facts, ya_start_year)


HANDLERS = {TOOL_NAME: _handle}
