"""Clean-room Cap. 588 AFRC PIE Auditor & CPA Disciplinary Ceilings, Review Windows & Schedule 7 Levies (?packs=accounting)."""

from __future__ import annotations

import datetime as dt
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "accounting"
FACT_FILE = "facts/cap588_afrc_pie_gates.json"
SUBJECT_CATEGORIES = (
    "pie_auditor",
    "registered_responsible_person",
    "cpa_or_practice_unit",
)
MAX_AMOUNT_CENTS = 1_000_000_000_000_000
MAX_ENGAGEMENTS = 100_000

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap588_pie_regime_effective": "2019-10-01",
    "cap588_sch7_levies_effective": "2022-01-01",
    "cap588_expanded_cpa_regime_effective": "2022-10-01",
}

LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Accounting.AfrcPieGates.cap588_cutoff_order",
    "HKRules.Rules.Accounting.AfrcPieGates.pie_regime_active_iff_on_or_after_2019",
    "HKRules.Rules.Accounting.AfrcPieGates.cpa_regime_active_iff_on_or_after_2022",
    "HKRules.Rules.Accounting.AfrcPieGates.pre_2019_no_afrc_jurisdiction",
    "HKRules.Rules.Accounting.AfrcPieGates.pie_ceiling_ge_10m_and_ge_3x_benefit",
    "HKRules.Rules.Accounting.AfrcPieGates.pie_ceiling_multiplier_binding_iff",
    "HKRules.Rules.Accounting.AfrcPieGates.pie_ceiling_monotone_in_benefit",
    "HKRules.Rules.Accounting.AfrcPieGates.cpa_ceiling_strictly_below_pie_floor",
    "HKRules.Rules.Accounting.AfrcPieGates.penalty_excess_zero_iff_within_ceiling",
    "HKRules.Rules.Accounting.AfrcPieGates.review_21_day_exact_window",
    "HKRules.Rules.Accounting.AfrcPieGates.sch7_levies_inactive_before_2022",
    "HKRules.Rules.Accounting.AfrcPieGates.pie_auditor_levy_zero_engagements_flat_2000",
    "HKRules.Rules.Accounting.AfrcPieGates.pie_auditor_levy_positive_exceeds_flat_min",
    "HKRules.Rules.Accounting.AfrcPieGates.securities_tx_levy_both_sides_double_per_side",
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap588_afrc_pie_eval",
        "description": (
            "Evaluates Hong Kong Accounting and Financial Reporting Council Ordinance (Cap. 588) "
            "effective-date routing (2019-10-01 PIE auditor regime; 2022-01-01 Schedule 7 levies; "
            "2022-10-01 expanded CPA/practice-unit regime), disciplinary pecuniary penalty ceilings "
            "(s. 37D(3)(b)(iv) / s. 37E max(HK$10M, 3x profit/loss avoided); s. 37CA(2)(b) HK$500k), "
            "s. 37M / s. 37Q 21-day Review Tribunal windows (with s. 37R good-cause extension), and "
            "Schedule 7 annual/transaction levies (0.00015% per side, 4.2% PIE listing fee levy, "
            "and HK$2,000 flat or HK$6,155*N + 0.147%*TR PIE auditor levy)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "misconduct_date": {
                    "type": "string",
                    "description": "ISO date YYYY-MM-DD of the relevant misconduct (1900-01-01..2100-12-31) for effective-date regime routing.",
                },
                "subject_category": {
                    "type": "string",
                    "enum": list(SUBJECT_CATEGORIES),
                    "description": "Regulated subject: 'pie_auditor' (s. 37D), 'registered_responsible_person' (s. 37E), or 'cpa_or_practice_unit' (s. 37CA).",
                },
                "profit_gained_or_loss_avoided_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_AMOUNT_CENTS,
                    "default": 0,
                    "description": "Profit gained or loss avoided in integer HKD cents (used for 3x ceiling on PIE auditor / RRP).",
                },
                "proposed_penalty_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_AMOUNT_CENTS,
                    "default": 0,
                    "description": "Proposed pecuniary penalty in integer HKD cents to test against statutory ceiling.",
                },
                "notice_issued_date": {
                    "type": ["string", "null"],
                    "description": "Optional ISO date YYYY-MM-DD when AFRC issued notice of the specified decision (s. 37M / s. 37Q 21-day clock).",
                },
                "review_filing_date": {
                    "type": ["string", "null"],
                    "description": "Optional ISO date YYYY-MM-DD when application for review was filed with the AFRRT.",
                },
                "extension_granted_good_cause": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if the Review Tribunal granted a s. 37R time extension for good cause.",
                },
                "levy_year_date": {
                    "type": ["string", "null"],
                    "description": "Optional ISO date YYYY-MM-DD governing Schedule 7 levies (defaults to misconduct_date when omitted).",
                },
                "securities_consideration_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_AMOUNT_CENTS,
                    "default": 0,
                    "description": "Securities transaction consideration in integer HKD cents for Sch. 7 s. 1 (0.00015% per side, half-up to nearest cent).",
                },
                "pie_annual_listing_fee_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_AMOUNT_CENTS,
                    "default": 0,
                    "description": "PIE prepaid annual SEHK listing fee in integer HKD cents for Sch. 7 s. 2 (4.2%, half-up to nearest cent).",
                },
                "pie_engagements_n": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_ENGAGEMENTS,
                    "default": 0,
                    "description": "Number of specified PIE engagements as at 31 December of preceding calendar year (Sch. 7 s. 3).",
                },
                "pie_total_remuneration_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_AMOUNT_CENTS,
                    "default": 0,
                    "description": "Total cash-basis remuneration paid by PIEs in preceding calendar year in integer HKD cents (Sch. 7 s. 3).",
                },
                "compute_auditor_levy": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set True to compute the flat HK$2,000 PIE auditor levy when pie_engagements_n == 0 (automatically computed when N > 0).",
                },
            },
            "required": ["misconduct_date", "subject_category"],
        },
    }
]


def _round_half_up_ratio(amount: int, num: int, den: int) -> int:
    return (amount * num + (den // 2)) // den


def _validate_date_range(d: dt.date, field: str) -> dt.date:
    if d.year < 1900 or d.year > 2100:
        raise ValueError(f"Field '{field}' must be between 1900-01-01 and 2100-12-31.")
    return d


def _opt_iso_date(arguments: dict[str, Any], key: str) -> dt.date | None:
    raw = arguments.get(key)
    if raw is None:
        return None
    if isinstance(raw, str) and raw == "":
        return None
    return _validate_date_range(req_iso_date(raw, key), key)


def handle_cap588_afrc_pie(arguments: dict[str, Any]) -> dict[str, Any]:
    params = load_fact_json(FACT_FILE)
    cutoffs = params["cutoffs"]
    ceilings = params["disciplinary_ceilings"]
    review = params["review_tribunal"]
    levies = params["schedule_7_levies"]

    pie_cutoff = dt.date.fromisoformat(cutoffs["pie_regime_effective_date"])
    sch7_cutoff = dt.date.fromisoformat(cutoffs["sch7_levies_effective_date"])
    cpa_cutoff = dt.date.fromisoformat(cutoffs["expanded_cpa_regime_effective_date"])

    misconduct_date = _validate_date_range(req_iso_date(arguments.get("misconduct_date"), "misconduct_date"), "misconduct_date")
    subject = req_enum(arguments, "subject_category", SUBJECT_CATEGORIES)
    benefit_cents = req_int(arguments, "profit_gained_or_loss_avoided_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    proposed_penalty = req_int(arguments, "proposed_penalty_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)

    notice_date = _opt_iso_date(arguments, "notice_issued_date")
    filing_date = _opt_iso_date(arguments, "review_filing_date")
    ext_good_cause = req_bool(arguments, "extension_granted_good_cause", default=False)

    if filing_date is not None and notice_date is None:
        raise ValueError("Field 'notice_issued_date' is required when 'review_filing_date' is provided.")
    if filing_date is not None and notice_date is not None and filing_date < notice_date:
        raise ValueError("Field 'review_filing_date' cannot precede 'notice_issued_date'.")

    levy_date = _opt_iso_date(arguments, "levy_year_date") or misconduct_date
    tx_consideration = req_int(arguments, "securities_consideration_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    pie_listing_fee = req_int(arguments, "pie_annual_listing_fee_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    pie_n = req_int(arguments, "pie_engagements_n", default=0, min_val=0, max_val=MAX_ENGAGEMENTS)
    pie_tr = req_int(arguments, "pie_total_remuneration_cents", default=0, min_val=0, max_val=MAX_AMOUNT_CENTS)
    compute_auditor_levy = req_bool(arguments, "compute_auditor_levy", default=False)

    # Effective-date regime routing
    if misconduct_date < pie_cutoff:
        regime_applied = "pre_2019_hkicpa_legacy"
    elif misconduct_date < cpa_cutoff:
        regime_applied = "frc_2019_pie_regime"
    else:
        regime_applied = "afrc_2022_expanded_regime"

    # Disciplinary penalty ceiling (Part 3B)
    pie_base = int(ceilings["pie_auditor_base_ceiling_cents"])
    pie_mult = int(ceilings["pie_auditor_profit_multiplier"])
    cpa_cap = int(ceilings["cpa_non_pie_ceiling_cents"])

    if subject in ("pie_auditor", "registered_responsible_person"):
        afrc_jurisdiction = misconduct_date >= pie_cutoff
        if afrc_jurisdiction:
            mult_amount = pie_mult * benefit_cents
            multiplier_binding = mult_amount > pie_base
            penalty_ceiling = mult_amount if multiplier_binding else pie_base
            penalty_provision = "cap588_s37d_3_b_iv" if subject == "pie_auditor" else "cap588_s37e"
        else:
            multiplier_binding = False
            penalty_ceiling = 0
            penalty_provision = "none_legacy_hkicpa"
    else:
        afrc_jurisdiction = misconduct_date >= cpa_cutoff
        multiplier_binding = False
        if afrc_jurisdiction:
            penalty_ceiling = cpa_cap
            penalty_provision = "cap588_s37ca_2_b"
        else:
            penalty_ceiling = 0
            penalty_provision = "none_legacy_hkicpa"

    within_ceiling = afrc_jurisdiction and (proposed_penalty <= penalty_ceiling)
    penalty_excess = (proposed_penalty - penalty_ceiling) if (afrc_jurisdiction and proposed_penalty > penalty_ceiling) else 0

    # Review Tribunal window (Part 3C: ss. 37M, 37Q, 37R)
    spec_days = int(review["specified_period_days"])
    if notice_date is None:
        review_notice_issued = False
        review_deadline_str = ""
        review_days_elapsed = 0
        review_within_period = False
        review_status = "not_applicable"
    else:
        review_notice_issued = True
        deadline_date = notice_date + dt.timedelta(days=spec_days)
        review_deadline_str = deadline_date.isoformat()
        if filing_date is None:
            review_days_elapsed = 0
            review_within_period = False
            review_status = "awaiting_filing"
        else:
            review_days_elapsed = (filing_date - notice_date).days
            if review_days_elapsed <= spec_days:
                review_within_period = True
                review_status = "timely_within_21_days"
            elif ext_good_cause:
                review_within_period = False
                review_status = "late_extended_good_cause"
            else:
                review_within_period = False
                review_status = "late_time_barred"

    # Schedule 7 levies (effective 2022-01-01)
    sch7_active = levy_date >= sch7_cutoff
    if sch7_active:
        tx_per_side = _round_half_up_ratio(
            tx_consideration,
            int(levies["securities_tx_levy_num"]),
            int(levies["securities_tx_levy_den"]),
        )
        tx_both_sides = tx_per_side * 2
        pie_listing_levy = _round_half_up_ratio(
            pie_listing_fee,
            int(levies["pie_listing_levy_num"]),
            int(levies["pie_listing_levy_den"]),
        )
        if pie_n > 0:
            auditor_fixed = int(levies["pie_auditor_per_engagement_cents"]) * pie_n
            auditor_var = _round_half_up_ratio(
                pie_tr,
                int(levies["pie_auditor_remuneration_num"]),
                int(levies["pie_auditor_remuneration_den"]),
            )
        elif compute_auditor_levy:
            auditor_fixed = int(levies["pie_auditor_flat_zero_cents"])
            auditor_var = 0
        else:
            auditor_fixed = 0
            auditor_var = 0
    else:
        tx_per_side = 0
        tx_both_sides = 0
        pie_listing_levy = 0
        auditor_fixed = 0
        auditor_var = 0

    auditor_total = auditor_fixed + auditor_var

    return {
        "ok": True,
        "rule_id": "cap588.afrc.pie_gates",
        "verification_tier": "tier3_lean4_proved",
        "lean_theorems": list(LEAN_THEOREMS),
        "regime_applied": regime_applied,
        "subject_category": subject,
        "afrc_disciplinary_jurisdiction": afrc_jurisdiction,
        "penalty_provision": penalty_provision,
        "statutory_penalty_ceiling_cents": penalty_ceiling,
        "ceiling_multiplier_binding": multiplier_binding,
        "within_statutory_ceiling": within_ceiling,
        "penalty_excess_cents": penalty_excess,
        "review_specified_period_days": spec_days,
        "review_notice_issued": review_notice_issued,
        "review_deadline_date": review_deadline_str,
        "review_days_elapsed": review_days_elapsed,
        "review_within_specified_period": review_within_period,
        "review_filing_status": review_status,
        "sch7_levies_active": sch7_active,
        "securities_tx_levy_per_side_cents": tx_per_side,
        "securities_tx_levy_both_sides_cents": tx_both_sides,
        "pie_listing_levy_cents": pie_listing_levy,
        "pie_auditor_levy_fixed_cents": auditor_fixed,
        "pie_auditor_levy_variable_cents": auditor_var,
        "pie_auditor_levy_total_cents": auditor_total,
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS = {"hk_cap588_afrc_pie_eval": handle_cap588_afrc_pie}
