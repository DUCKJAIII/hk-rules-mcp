"""Cap. 112 tax dispute, error-correction, surcharge & penalty appeal plugin (ss. 64, 66, 67, 68(9), 69, 70A, 71, 82A, 82B)."""

from __future__ import annotations

from calendar import monthrange
import datetime as dt
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "accounting"
TOOL = "hk_cap112_objection_appeal_eval"
FACT_FILE = "facts/cap112_objection_appeal_s64_s66.json"
HOLIDAY_FILE = "facts/hk_public_holidays.json"
STATUTORY_CUTOFFS = {
    "cap112_s82a_2010_baseline": "2010-03-12",
    "cap112_s71_surcharge_text_2012": "2012-02-09",
    "cap112_s68_s69_bor_reform_2016": "2016-04-01",
}

LAST_DATE = "2099-12-31"
MAX_CENTS = 10**15
MAX_WEATHER_DATES = 60
SUNDAY = 6

MODES = (
    "s64_objection",
    "s66_bor_appeal",
    "s70a_error_claim",
    "s71_surcharge",
    "s82a_penalty_appeal",
)
ERROR_KINDS = (
    "return_error_or_omission",
    "arithmetical_error",
    "legal_interpretation_only",
)
BREACH_KINDS = (
    "incorrect_return_or_omission",
    "late_return_or_non_notification",
    "foreign_tax_or_tp_adjustment",
    "fsie_or_patent_box_s15j",
    "top_up_tax_return_s82a_1l",
)

S64_LEAN_THEOREMS = (
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_rollover_ge_raw_and_unblocked",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_valid_without_extension_iff",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_estimated_without_return_never_valid",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s64_holiday_coverage_stepdown_honesty",
)
S66_LEAN_THEOREMS = (
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_costs_cap_cutoff_exact",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_valid_in_time_iff",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_missing_enclosure_or_service_invalid",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s66_holiday_coverage_stepdown_honesty",
)
S70A_LEAN_THEOREMS = (
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_raw_deadline_is_max_of_limbs",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_eligible_iff_all_gates",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_prevailing_practice_bars_correction",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s70a_holiday_coverage_stepdown_honesty",
)
S71_LEAN_THEOREMS = (
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_first_surcharge_cap_exact",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_further_surcharge_cap_exact",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_balance_overpaid_conservation",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s71_full_holdover_eliminates_surcharge",
)
S82A_LEAN_THEOREMS = (
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_multiple_is_zero_one_or_three",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_ceiling_bounds_and_bar_zero",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_under_21d_representation_defective",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_costs_cap_cutoff_exact",
    "HKRules.Rules.IRD.ObjectionAppealS64S66.s82a_holiday_coverage_stepdown_honesty",
)

_LEAN_THEOREMS_BY_MODE = {
    "s64_objection": S64_LEAN_THEOREMS,
    "s66_bor_appeal": S66_LEAN_THEOREMS,
    "s70a_error_claim": S70A_LEAN_THEOREMS,
    "s71_surcharge": S71_LEAN_THEOREMS,
    "s82a_penalty_appeal": S82A_LEAN_THEOREMS,
}

_DAY = {"type": "string", "format": "date"}
_CENTS = {"type": "integer", "minimum": 0, "maximum": MAX_CENTS}
_WEATHER = {
    "type": "array",
    "maxItems": MAX_WEATHER_DATES,
    "items": _DAY,
    "description": (
        "Dates with a gale (No. 8+) or black rainstorm warning under Cap. 1 s. 71(1)(b), "
        "each in canonical YYYY-MM-DD format."
    ),
}

_FIELDS: dict[str, dict[str, Any]] = {
    "s64_objection": {
        "notice_date": {**_DAY, "description": "Date printed on the IRD Notice of Assessment (YYYY-MM-DD)."},
        "filing_date": {**_DAY, "description": "Date written objection is lodged with the Commissioner (YYYY-MM-DD)."},
        "is_estimated_s59_3": {
            "type": "boolean",
            "description": "True if the assessment is an estimated assessment under Cap. 112 s. 59(3).",
        },
        "return_enclosed": {
            "type": "boolean",
            "description": "True if a properly completed tax return accompanies the objection.",
        },
        "grounds_stated_precisely": {
            "type": "boolean",
            "description": "True if the written notice states precisely the grounds of objection (s. 64(1)).",
        },
        "reasonable_cause": {
            "type": "boolean",
            "description": "True if prevented by absence from HK, sickness, or other reasonable cause (s. 64(1) proviso).",
        },
        "severe_weather_dates": _WEATHER,
    },
    "s66_bor_appeal": {
        "determination_date": {
            **_DAY,
            "description": "Transmission date of Commissioner's written determination under s. 64(4) (YYYY-MM-DD).",
        },
        "appeal_date": {
            **_DAY,
            "description": "Date written notice of appeal reaches the Clerk to the Board of Review (YYYY-MM-DD).",
        },
        "has_determination_copy": {
            "type": "boolean",
            "description": "True if a copy of the Commissioner's written determination is enclosed (s. 66(1)).",
        },
        "has_reasons_and_facts": {
            "type": "boolean",
            "description": "True if copies of the reasons and statement of facts are enclosed (s. 66(1)).",
        },
        "has_grounds_statement": {
            "type": "boolean",
            "description": "True if a statement of the grounds of appeal is enclosed (s. 66(1)).",
        },
        "served_on_commissioner": {
            "type": "boolean",
            "description": "True if copies of the notice and grounds are concurrently served on CIR (s. 66(2)).",
        },
        "reasonable_cause": {
            "type": "boolean",
            "description": "True if prevented by illness, absence from HK, or other reasonable cause (s. 66(1A)).",
        },
        "severe_weather_dates": _WEATHER,
    },
    "s70a_error_claim": {
        "year_of_assessment": {
            "type": "string",
            "description": "Hong Kong Year of Assessment in exact 'YYYY/YY' format (1990/91 to 2090/91).",
        },
        "notice_served_date": {
            **_DAY,
            "description": "Date the relative Notice of Assessment was served (YYYY-MM-DD).",
        },
        "claim_date": {
            **_DAY,
            "description": "Date the written s. 70A application is lodged with the assessor (YYYY-MM-DD).",
        },
        "error_kind": {
            "type": "string",
            "enum": list(ERROR_KINDS),
            "description": "Nature of the alleged error under s. 70A(1).",
        },
        "matches_prevailing_practice": {
            "type": "boolean",
            "description": "True if the return/statement complied with practice generally prevailing when made.",
        },
        "severe_weather_dates": _WEATHER,
    },
    "s71_surcharge": {
        "due_date": {
            **_DAY,
            "description": "Fixed payment due date on the demand note (YYYY-MM-DD, on or after 2012-02-09).",
        },
        "as_of_date": {
            **_DAY,
            "description": "Evaluation date for late-payment surcharge calculation (YYYY-MM-DD).",
        },
        "tax_due_cents": {
            **_CENTS,
            "minimum": 1,
            "description": "Total tax demanded on the notice before holdover, in exact HK cents.",
        },
        "held_over_cents": {
            **_CENTS,
            "description": "Tax formally held over by Commissioner order under s. 71(2), in exact HK cents.",
        },
        "paid_on_time_cents": {
            **_CENTS,
            "description": "Cumulative tax paid on or before due_date, in exact HK cents.",
        },
        "paid_after_due_within_6m_cents": {
            **_CENTS,
            "description": "Additional payments made strictly after due_date and on/before 6 months end, in HK cents.",
        },
    },
    "s82a_penalty_appeal": {
        "breach_kind": {
            "type": "string",
            "enum": list(BREACH_KINDS),
            "description": "Category of s. 82A breach determining the statutory multiple (1x vs 3x) and commencement.",
        },
        "breach_date": {
            **_DAY,
            "description": "Date of breach or transaction (YYYY-MM-DD, on or after 2010-03-12).",
        },
        "undercharged_tax_cents": {
            **_CENTS,
            "description": "Tax undercharged (or that would have been undercharged) in exact HK cents.",
        },
        "reasonable_excuse": {
            "type": "boolean",
            "description": "True if the taxpayer had a reasonable excuse (or reasonable efforts for s. 82A(1G)).",
        },
        "prosecuted_same_facts": {
            "type": "boolean",
            "description": "True if prosecution has been instituted on the same facts (s. 82A(7) bar).",
        },
        "notice_of_intention_date": {
            **_DAY,
            "description": "Service date of s. 82A(4) Notice of Intention to Assess Additional Tax (YYYY-MM-DD).",
        },
        "representation_due_date": {
            **_DAY,
            "description": "Deadline given in the s. 82A(4) notice for written representations (YYYY-MM-DD).",
        },
        "additional_tax_notice_date": {
            **_DAY,
            "description": "Date of the s. 82A assessment notice for additional tax (YYYY-MM-DD).",
        },
        "appeal_date": {
            **_DAY,
            "description": "Date direct s. 82B appeal reaches the Clerk to the Board of Review (YYYY-MM-DD).",
        },
        "has_intention_and_reps_copy": {
            "type": "boolean",
            "description": "True if copies of s. 82A(4) notice and written representations are enclosed (s. 82B(1)).",
        },
        "has_grounds_statement": {
            "type": "boolean",
            "description": "True if a statement of grounds of appeal is enclosed (s. 82B(1)).",
        },
        "served_on_commissioner": {
            "type": "boolean",
            "description": "True if copies of notice and grounds are concurrently served on CIR (s. 82B(2)).",
        },
        "severe_weather_dates": _WEATHER,
    },
}

_REQUIRED: dict[str, tuple[str, ...]] = {
    "s64_objection": (
        "notice_date",
        "filing_date",
        "is_estimated_s59_3",
        "return_enclosed",
        "grounds_stated_precisely",
        "reasonable_cause",
    ),
    "s66_bor_appeal": (
        "determination_date",
        "appeal_date",
        "has_determination_copy",
        "has_reasons_and_facts",
        "has_grounds_statement",
        "served_on_commissioner",
        "reasonable_cause",
    ),
    "s70a_error_claim": (
        "year_of_assessment",
        "notice_served_date",
        "claim_date",
        "error_kind",
        "matches_prevailing_practice",
    ),
    "s71_surcharge": (
        "due_date",
        "as_of_date",
        "tax_due_cents",
        "held_over_cents",
        "paid_on_time_cents",
        "paid_after_due_within_6m_cents",
    ),
    "s82a_penalty_appeal": (
        "breach_kind",
        "breach_date",
        "undercharged_tax_cents",
        "reasonable_excuse",
        "prosecuted_same_facts",
        "notice_of_intention_date",
        "representation_due_date",
        "additional_tax_notice_date",
        "appeal_date",
        "has_intention_and_reps_copy",
        "has_grounds_statement",
        "served_on_commissioner",
    ),
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": TOOL,
        "description": (
            "Hong Kong Inland Revenue Ordinance (Cap. 112) dispute, error-correction, surcharge & penalty "
            "appeal router: s. 64(1) 1-month assessment objection, s. 66(1)/(1A)/(2) Board of Review appeal "
            "(plus s. 67 transfer, s. 68(9)/Sch. 5 costs cap & s. 69 2016-04-01 leave-to-appeal reform), "
            "s. 70A(1)/(2) 6-year/6-month error-or-omission claim, s. 71(5)/(5A) 5% + 10% late-tax "
            "surcharges (holdover-aware), and s. 82A/82B 3x/1x additional-tax ceiling, 21-day notice "
            "representations & direct 1-month BoR appeal. Uses exact integer HK cents and Cap. 1 s. 71(1)(b) "
            "holiday rollover. See also hk_provisional_tax_holdover_eval for multi-instalment s. 71 schedules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": (
                        "Evaluation mode: s64_objection, s66_bor_appeal, s70a_error_claim, "
                        "s71_surcharge, or s82a_penalty_appeal. Pass only the chosen mode's fields."
                    ),
                },
                **{key: schema for fields in _FIELDS.values() for key, schema in fields.items()},
            },
            "required": ["mode"],
            "additionalProperties": False,
        },
    }
]


def _iso_strict(raw: Any, field: str, earliest: str = "") -> dt.date:
    day = req_iso_date(raw, field)
    if day.isoformat() != raw or raw > LAST_DATE:
        raise ValueError(f"{field} must use canonical YYYY-MM-DD and be no later than {LAST_DATE}.")
    if earliest and raw < earliest:
        raise ValueError(f"{field} must be on or after {earliest}.")
    return day


def _parse_yoa_strict(raw: Any) -> tuple[int, str]:
    if not isinstance(raw, str) or len(raw) != 7 or raw[4] != "/":
        raise ValueError("year_of_assessment must use exact 'YYYY/YY' format.")
    p1, p2 = raw[:4], raw[5:]
    if not (p1.isascii() and p1.isdigit() and p2.isascii() and p2.isdigit()):
        raise ValueError("year_of_assessment must use ASCII digits in 'YYYY/YY' format.")
    start_year, end_two = int(p1), int(p2)
    if start_year < 1990 or start_year > 2090 or end_two != (start_year + 1) % 100:
        raise ValueError("year_of_assessment must span 1990/91..2090/91 with consistent YY suffix.")
    return start_year, raw


def _parse_weather_dates(args: dict[str, Any]) -> set[dt.date]:
    raw = args.get("severe_weather_dates", [])
    if not isinstance(raw, list) or len(raw) > MAX_WEATHER_DATES:
        raise ValueError(f"severe_weather_dates must be a list of at most {MAX_WEATHER_DATES} dates.")
    return {_iso_strict(item, "severe_weather_dates") for item in raw}


def _add_months(day: dt.date, months: int) -> dt.date:
    idx = day.year * 12 + (day.month - 1) + months
    year, month = idx // 12, idx % 12 + 1
    return dt.date(year, month, min(day.day, monthrange(year, month)[1]))


def _next_open_day(day: dt.date, warned: set[dt.date]) -> dt.date:
    from hk_rules_mcp import mcp_server

    holidays = mcp_server.load_holidays()
    cur = day
    while cur.weekday() == SUNDAY or cur.isoformat() in holidays or cur in warned:
        cur += dt.timedelta(days=1)
    return cur


def _span_years(raw: dt.date, effective: dt.date) -> set[int]:
    return set(range(raw.year, effective.year + 1))


def _eval_s64(args: dict[str, Any], facts: dict[str, Any]) -> tuple[dict[str, Any], set[int]]:
    rule = facts["s64_objection"]
    notice = _iso_strict(args["notice_date"], "notice_date")
    filing = _iso_strict(args["filing_date"], "filing_date")
    if filing < notice:
        raise ValueError("filing_date must be on or after notice_date.")
    is_est = req_bool(args, "is_estimated_s59_3", default=False)
    ret_enc = req_bool(args, "return_enclosed", default=False)
    grounds = req_bool(args, "grounds_stated_precisely", default=False)
    reason = req_bool(args, "reasonable_cause", default=False)
    warned = _parse_weather_dates(args)

    raw_due = _add_months(notice, rule["window_months"])
    eff_due = _next_open_day(raw_due, warned)
    in_time = filing <= eff_due
    est_ok = (not is_est) or ret_enc
    if not grounds:
        outcome = "invalid_missing_precise_grounds"
    elif not est_ok:
        outcome = "invalid_missing_return_s59_3"
    elif in_time:
        outcome = "valid_in_time"
    elif reason:
        outcome = "late_extension_discretionary"
    else:
        outcome = "out_of_time_final_s70"
    res = {
        "rule_id": "cap112.s64_objection",
        "section": "Cap. 112 s. 64(1)",
        "notice_date": notice.isoformat(),
        "filing_date": filing.isoformat(),
        "raw_deadline": raw_due.isoformat(),
        "effective_deadline": eff_due.isoformat(),
        "rollover_days": (eff_due - raw_due).days,
        "in_time": in_time,
        "estimated_return_ok": est_ok,
        "valid_without_extension": grounds and est_ok and in_time,
        "outcome": outcome,
        "tax_payable_despite_objection": True,
        "s70_final_if_unaccepted": outcome == "out_of_time_final_s70",
    }
    return res, _span_years(raw_due, eff_due)


def _eval_s66(args: dict[str, Any], facts: dict[str, Any]) -> tuple[dict[str, Any], set[int]]:
    rule = facts["s66_bor_appeal"]
    det = _iso_strict(args["determination_date"], "determination_date")
    app = _iso_strict(args["appeal_date"], "appeal_date")
    if app < det:
        raise ValueError("appeal_date must be on or after determination_date.")
    has_det = req_bool(args, "has_determination_copy", default=False)
    has_rf = req_bool(args, "has_reasons_and_facts", default=False)
    has_gr = req_bool(args, "has_grounds_statement", default=False)
    served = req_bool(args, "served_on_commissioner", default=False)
    reason = req_bool(args, "reasonable_cause", default=False)
    warned = _parse_weather_dates(args)

    raw_due = _add_months(det, rule["window_months"])
    eff_due = _next_open_day(raw_due, warned)
    in_time = app <= eff_due
    enclosures_ok = has_det and has_rf and has_gr
    if not enclosures_ok:
        outcome = "invalid_missing_enclosures_s66_1"
    elif not served:
        outcome = "invalid_not_served_s66_2"
    elif in_time:
        outcome = "valid_in_time"
    elif reason:
        outcome = "late_extension_discretionary_s66_1a"
    else:
        outcome = "out_of_time_barred"

    post_reform = det.isoformat() >= rule["bor_reform_cutoff"]
    costs_cap = rule["costs_cap_post_2016_cents"] if post_reform else rule["costs_cap_pre_2016_cents"]
    res = {
        "rule_id": "cap112.s66_bor_appeal",
        "section": "Cap. 112 ss. 66(1)-(2), 67, 68(9), 69 & Sch. 5 Pt. 1",
        "determination_date": det.isoformat(),
        "appeal_date": app.isoformat(),
        "raw_deadline": raw_due.isoformat(),
        "effective_deadline": eff_due.isoformat(),
        "rollover_days": (eff_due - raw_due).days,
        "in_time": in_time,
        "enclosures_complete": enclosures_ok,
        "outcome": outcome,
        "s67_transfer_notice_days": rule["s67_transfer_notice_days"],
        "post_2016_bor_reform": post_reform,
        "bor_costs_cap_cents": costs_cap,
        "s69_appeal_regime": "leave_to_appeal_cfi_1m_ca_14d" if post_reform else "case_stated_pre_2016",
        "s69_ca_refusal_window_days": rule["s69_ca_refusal_window_days"] if post_reform else None,
    }
    return res, _span_years(raw_due, eff_due)


def _eval_s70a(args: dict[str, Any], facts: dict[str, Any]) -> tuple[dict[str, Any], set[int]]:
    rule = facts["s70a_error_claim"]
    start_year, yoa = _parse_yoa_strict(args["year_of_assessment"])
    served = _iso_strict(args["notice_served_date"], "notice_served_date")
    claim = _iso_strict(args["claim_date"], "claim_date")
    if claim < served:
        raise ValueError("claim_date must be on or after notice_served_date.")
    err_kind = req_enum(args, "error_kind", ERROR_KINDS)
    prevailing = req_bool(args, "matches_prevailing_practice", default=False)
    warned = _parse_weather_dates(args)

    yoa_end = dt.date(start_year + 1, 3, 31)
    six_year_raw = dt.date(start_year + 1 + rule["after_yoa_years"], 3, 31)
    six_month_raw = _add_months(served, rule["after_notice_months"])
    if six_year_raw >= six_month_raw:
        raw_due = six_year_raw
        governing_limb = "six_years_after_yoa_end"
    else:
        raw_due = six_month_raw
        governing_limb = "six_months_after_notice_served"
    eff_due = _next_open_day(raw_due, warned)
    in_time = claim <= eff_due
    eligible_kind = err_kind != "legal_interpretation_only"
    if not in_time:
        outcome = "out_of_time_s70a_barred"
    elif not eligible_kind:
        outcome = "ineligible_not_error_or_omission"
    elif prevailing:
        outcome = "barred_prevailing_practice_proviso"
    else:
        outcome = "eligible_s70a_correction"
    res = {
        "rule_id": "cap112.s70a_error_claim",
        "section": "Cap. 112 s. 70A(1)-(2)",
        "year_of_assessment": yoa,
        "yoa_end_date": yoa_end.isoformat(),
        "six_year_raw_deadline": six_year_raw.isoformat(),
        "six_month_raw_deadline": six_month_raw.isoformat(),
        "governing_limb": governing_limb,
        "raw_deadline": raw_due.isoformat(),
        "effective_deadline": eff_due.isoformat(),
        "rollover_days": (eff_due - raw_due).days,
        "in_time": in_time,
        "error_kind": err_kind,
        "eligible_error_kind": eligible_kind,
        "outcome": outcome,
        "refusal_objection_window_months": rule["refusal_objection_months"],
    }
    return res, _span_years(raw_due, eff_due)


def _eval_s71(args: dict[str, Any], facts: dict[str, Any]) -> tuple[dict[str, Any], set[int]]:
    rule = facts["s71_surcharge"]
    due = _iso_strict(args["due_date"], "due_date", rule["text_in_force_from"])
    as_of = _iso_strict(args["as_of_date"], "as_of_date")
    tax_due = req_int(args, "tax_due_cents", min_val=1, max_val=MAX_CENTS)
    held_over = req_int(args, "held_over_cents", min_val=0, max_val=MAX_CENTS)
    if held_over > tax_due:
        raise ValueError("held_over_cents must not exceed tax_due_cents.")
    paid_on_time = req_int(args, "paid_on_time_cents", min_val=0, max_val=MAX_CENTS)
    paid_after_6m = req_int(args, "paid_after_due_within_6m_cents", min_val=0, max_val=MAX_CENTS)
    if as_of <= due and paid_after_6m > 0:
        raise ValueError("paid_after_due_within_6m_cents must be 0 on or before due_date.")

    net_payable = tax_due - held_over
    in_default = (as_of > due) and (paid_on_time < net_payable)
    tax_in_default = (net_payable - paid_on_time) if in_default else 0
    first_surcharge = (tax_in_default * rule["first_max_percent"]) // 100
    six_months_end = _add_months(due, rule["further_after_months"])
    over_6m = in_default and (as_of > six_months_end)
    unpaid_after_6m = max(0, tax_in_default + first_surcharge - paid_after_6m) if over_6m else 0
    further_surcharge = (unpaid_after_6m * rule["further_max_percent"]) // 100
    total_surcharge = first_surcharge + further_surcharge
    total_paid = paid_on_time + paid_after_6m
    left = net_payable + total_surcharge - total_paid
    balance = max(0, left)
    overpaid = max(0, -left)
    if over_6m:
        status = "in_default_over_6m_10pct"
    elif in_default:
        status = "in_default_5pct"
    elif as_of <= due and balance > 0:
        status = "up_to_date"
    else:
        status = "paid_in_time"
    res = {
        "rule_id": "cap112.s71_surcharge",
        "section": "Cap. 112 s. 71(1), (2), (5) and (5A)",
        "due_date": due.isoformat(),
        "as_of_date": as_of.isoformat(),
        "six_months_end": six_months_end.isoformat(),
        "net_payable_cents": net_payable,
        "in_default": in_default,
        "over_6_months": over_6m,
        "tax_in_default_cents": tax_in_default,
        "first_surcharge_max_cents": first_surcharge,
        "unpaid_after_6m_cents": unpaid_after_6m,
        "further_surcharge_max_cents": further_surcharge,
        "total_surcharge_max_cents": total_surcharge,
        "total_paid_cents": total_paid,
        "balance_max_cents": balance,
        "overpaid_cents": overpaid,
        "status": status,
    }
    return res, set()


def _eval_s82a(args: dict[str, Any], facts: dict[str, Any]) -> tuple[dict[str, Any], set[int]]:
    rule = facts["s82a_penalty_appeal"]
    breach = req_enum(args, "breach_kind", BREACH_KINDS)
    breach_cfg = rule["breaches"][breach]
    breach_dt = _iso_strict(args["breach_date"], "breach_date", rule["baseline_in_force_from"])
    undercharged = req_int(args, "undercharged_tax_cents", min_val=0, max_val=MAX_CENTS)
    excuse = req_bool(args, "reasonable_excuse", default=False)
    prosecuted = req_bool(args, "prosecuted_same_facts", default=False)
    noi_dt = _iso_strict(args["notice_of_intention_date"], "notice_of_intention_date")
    rep_due = _iso_strict(args["representation_due_date"], "representation_due_date")
    if rep_due < noi_dt:
        raise ValueError("representation_due_date must be on or after notice_of_intention_date.")
    at_dt = _iso_strict(args["additional_tax_notice_date"], "additional_tax_notice_date")
    if at_dt < noi_dt:
        raise ValueError("additional_tax_notice_date must be on or after notice_of_intention_date.")
    app_dt = _iso_strict(args["appeal_date"], "appeal_date")
    if app_dt < at_dt:
        raise ValueError("appeal_date must be on or after additional_tax_notice_date.")
    has_noi_reps = req_bool(args, "has_intention_and_reps_copy", default=False)
    has_grounds = req_bool(args, "has_grounds_statement", default=False)
    served = req_bool(args, "served_on_commissioner", default=False)
    warned = _parse_weather_dates(args)

    in_force = breach_dt.isoformat() >= breach_cfg["in_force_from"]
    barred = (not in_force) or excuse or prosecuted
    max_mult = 0 if barred else breach_cfg["max_multiple"]
    ceiling = undercharged * max_mult

    rep_raw = noi_dt + dt.timedelta(days=rule["min_representation_days"])
    rep_eff = _next_open_day(rep_raw, warned)
    rep_window_days = (rep_due - noi_dt).days
    rep_valid = rep_due >= rep_eff

    app_raw = _add_months(at_dt, rule["appeal_window_months"])
    app_eff = _next_open_day(app_raw, warned)
    app_in_time = app_dt <= app_eff
    enclosures_ok = has_noi_reps and has_grounds

    if not in_force:
        outcome = "penalty_not_in_force_at_breach_date"
    elif prosecuted:
        outcome = "penalty_barred_s82a_7_prosecuted"
    elif excuse:
        outcome = "penalty_barred_reasonable_excuse"
    elif not rep_valid:
        outcome = "procedural_defect_s82a_4_under_21d"
    elif not enclosures_ok:
        outcome = "appeal_invalid_missing_enclosures_s82b_1"
    elif not served:
        outcome = "appeal_invalid_not_served_s82b_2"
    elif app_in_time:
        outcome = "appeal_valid_direct_bor_s82b"
    else:
        outcome = "appeal_out_of_time_s82b_1a_extension_needed"

    post_reform = at_dt.isoformat() >= rule["bor_reform_cutoff"]
    costs_cap = rule["costs_cap_post_2016_cents"] if post_reform else rule["costs_cap_pre_2016_cents"]
    res = {
        "rule_id": "cap112.s82a_penalty_appeal",
        "section": f"Cap. 112 ss. {breach_cfg['section']}, 82A(4), 82A(7), 82B(1)-(3) & 68(9)",
        "breach_kind": breach,
        "breach_date": breach_dt.isoformat(),
        "breach_in_force": in_force,
        "undercharged_tax_cents": undercharged,
        "max_multiple": max_mult,
        "additional_tax_max_cents": ceiling,
        "tax_and_penalty_max_cents": undercharged + ceiling,
        "min_representation_raw_date": rep_raw.isoformat(),
        "min_representation_effective_date": rep_eff.isoformat(),
        "representation_window_days": rep_window_days,
        "representation_notice_valid": rep_valid,
        "appeal_raw_deadline": app_raw.isoformat(),
        "appeal_effective_deadline": app_eff.isoformat(),
        "appeal_rollover_days": (app_eff - app_raw).days,
        "appeal_in_time": app_in_time,
        "enclosures_complete": enclosures_ok,
        "bor_costs_cap_cents": costs_cap,
        "post_2016_bor_reform": post_reform,
        "outcome": outcome,
    }
    return res, _span_years(rep_raw, rep_eff) | _span_years(app_raw, app_eff)


_EVALUATORS = {
    "s64_objection": _eval_s64,
    "s66_bor_appeal": _eval_s66,
    "s70a_error_claim": _eval_s70a,
    "s71_surcharge": _eval_s71,
    "s82a_penalty_appeal": _eval_s82a,
}


def handle_hk_cap112_objection_appeal_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    from hk_rules_mcp import mcp_server

    mode = req_enum(arguments, "mode", MODES)
    allowed = {"mode", *_FIELDS[mode]}
    extra = sorted(arguments.keys() - allowed)
    if extra:
        raise ValueError(f"Unknown or cross-mode field(s) for {mode}: {', '.join(extra)}.")
    if any(value is None for value in arguments.values()):
        raise ValueError("Null values are rejected; omit optional fields instead.")
    missing = [key for key in _REQUIRED[mode] if key not in arguments]
    if missing:
        raise ValueError(f"Missing required field(s) for {mode}: {', '.join(missing)}.")
    facts = load_fact_json(FACT_FILE)
    result, years = _EVALUATORS[mode](arguments, facts)
    receipt: dict[str, Any] = {
        "ok": True,
        "mode": mode,
        "verification_tier": "tier3_lean4_proved",
        "lean_theorems": list(_LEAN_THEOREMS_BY_MODE[mode]),
        **result,
        "fact_provenance": [fact_pin_for(FACT_FILE), *([fact_pin_for(HOLIDAY_FILE)] if years else [])],
    }
    if years:
        mcp_server._apply_holiday_coverage_guard(
            receipt, tuple(sorted(years)), mcp_server.load_holiday_coverage_years()
        )
        if receipt.get("holiday_coverage_complete") is False:
            receipt["verification_tier"] = "tier1_official_vectors"
            receipt["lean_theorems"] = []
            receipt.pop("lean_theorem_kinds", None)
    return receipt


HANDLERS = {TOOL: handle_hk_cap112_objection_appeal_eval}
