"""Cap. 609 Arbitration Ordinance deadlines and RHC/RDC Order 22 sanctioned offer costs/interest evaluator."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "statutes"
TOOL = "hk_cap609_arbitration_o22_eval"
FACT_FILE = "facts/cap609_arbitration_o22_costs.json"
STATUTORY_CUTOFFS = {
    "cap609_arbitration_ordinance": "2011-06-01",
    "rhc_rdc_o22_cjr_sanctioned_offers": "2009-04-02",
}

MODES = ("arbitration_deadlines", "sanctioned_offer_o22")
ACTION_TYPES = (
    "challenge_arbitrator_tribunal",
    "challenge_arbitrator_court",
    "challenge_jurisdiction_court",
    "award_correction_additional",
    "set_aside_award",
    "set_aside_enforcement_order",
    "sch2_question_of_law_appeal",
)
COURTS = ("high_court", "district_court")
OFFERORS = ("plaintiff_offer", "defendant_offer")

LAST_DATE = "2099-12-31"
MAX_CENTS = 10**14
MAX_DAYS = 36_500
MAX_RATE_BPS = 5_000

TIER3 = "tier3_lean4_proved"

ARB_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Litigation.ArbitrationO22.cap609_add_months_day_le_days_in_month",
    "HKRules.Rules.Litigation.ArbitrationO22.cap609_add_months_year_month_exact",
    "HKRules.Rules.Litigation.ArbitrationO22.cap609_action_deadline_positive",
    "HKRules.Rules.Litigation.ArbitrationO22.cap609_set_aside_uses_three_months",
    "HKRules.Rules.Litigation.ArbitrationO22.cap609_sch2_requires_opt_in",
    "HKRules.Rules.Litigation.ArbitrationO22.cap609_on_time_iff_filing_le_deadline",
)

O22_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Litigation.ArbitrationO22.o22_leave_required_iff_lt_28",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_plaintiff_trigger_iff_ge",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_defendant_trigger_iff_le",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_defendant_never_gets_judgment_interest",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_untriggered_zero_interest",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_enhanced_interest_monotone_principal",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_enhanced_interest_monotone_days",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_enhanced_interest_monotone_rate",
    "HKRules.Rules.Litigation.ArbitrationO22.o22_enhanced_rate_cap_when_triggered",
)

_DAY_SCHEMA = {"type": "string", "format": "date"}
_FIELDS: dict[str, dict[str, Any]] = {
    "arbitration_deadlines": {
        "action_type": {
            "type": "string",
            "enum": list(ACTION_TYPES),
            "description": (
                "Cap. 609 / RHC O. 73 procedural step: "
                "challenge_arbitrator_tribunal (s. 26 / Art. 13(2), 15 days), "
                "challenge_arbitrator_court (s. 26 / Art. 13(3), 30 days), "
                "challenge_jurisdiction_court (s. 34 / Art. 16(3), 30 days), "
                "award_correction_additional (s. 69 / Art. 33, 30 days), "
                "set_aside_award (s. 81 / Art. 34(3), 3 calendar months), "
                "set_aside_enforcement_order (RHC O. 73 r. 10(6), 14 days), "
                "sch2_question_of_law_appeal (Sch. 2 s. 6, 30 days; opt-in required)."
            ),
        },
        "event_date": {
            **_DAY_SCHEMA,
            "description": "Trigger date (YYYY-MM-DD, from 2011-06-01 to 2099-12-31), e.g. award receipt or service of order.",
        },
        "filing_date": {
            **_DAY_SCHEMA,
            "description": "Optional filing/application date (YYYY-MM-DD, >= event_date) to test timeliness.",
        },
        "sch2_opted_in": {
            "type": "boolean",
            "description": "True if parties expressly opted in to Cap. 609 Schedule 2 (required for sch2_question_of_law_appeal).",
        },
    },
    "sanctioned_offer_o22": {
        "offeror": {
            "type": "string",
            "enum": list(OFFERORS),
            "description": "plaintiff_offer (O. 22 r. 24) or defendant_offer (O. 22 r. 23).",
        },
        "court": {
            "type": "string",
            "enum": list(COURTS),
            "description": "high_court (Cap. 4A O. 22) or district_court (Cap. 336H O. 22). Defaults to high_court.",
        },
        "offer_date": {
            **_DAY_SCHEMA,
            "description": "Date the sanctioned offer was made (YYYY-MM-DD, from 2009-04-02 to 2099-12-31).",
        },
        "offer_cents": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_CENTS,
            "description": "Sanctioned offer amount in HK cents.",
        },
        "judgment_cents": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_CENTS,
            "description": "Judgment sum awarded in HK cents.",
        },
        "days_before_trial": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_DAYS,
            "description": "Days between offer_date and trial start; < 28 means court leave is required to accept.",
        },
        "judgment_rate_bps": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_RATE_BPS,
            "description": "Base judgment interest rate in basis points (default 800 = 8.00% p.a.).",
        },
        "days_post_expiry": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_DAYS,
            "description": "Days after latest acceptance date for enhanced-interest ceiling (default 0).",
        },
        "costs_principal_cents": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_CENTS,
            "description": "Optional recoverable costs base in HK cents for enhanced-interest ceiling (default 0).",
        },
    },
}

_REQUIRED = {
    "arbitration_deadlines": ["action_type", "event_date"],
    "sanctioned_offer_o22": ["offeror", "offer_date", "offer_cents", "judgment_cents", "days_before_trial"],
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": TOOL,
        "description": (
            "Hong Kong Arbitration Ordinance (Cap. 609) procedural deadlines (including RHC O. 73 r. 10(6) "
            "14-day enforcement set-aside and Schedule 2 s. 6 opt-in appeal) and RHC/RDC Order 22 "
            "sanctioned offer acceptance window, cost-consequence trigger, and integer-cent enhanced-interest ceiling."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": " ".join(f"{m} requires {', '.join(_REQUIRED[m])}." for m in MODES)
                    + " Fields of another mode are rejected.",
                },
                **{key: schema for fields in _FIELDS.values() for key, schema in fields.items()},
            },
            "required": ["mode"],
            "additionalProperties": False,
        },
    }
]


def _parse_bounded_date(raw: Any, field: str, lo: str, hi: str = LAST_DATE) -> date:
    parsed = req_iso_date(raw, field)
    if not isinstance(raw, str) or raw != parsed.isoformat():
        raise ValueError(f"{field} must use canonical YYYY-MM-DD without leading or trailing whitespace.")
    if not (lo <= raw <= hi):
        raise ValueError(f"{field} must use YYYY-MM-DD and be from {lo} to {hi}.")
    return parsed


def _add_months(day: date, months: int) -> date:
    idx = day.year * 12 + (day.month - 1) + months
    year, month = idx // 12, idx % 12 + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def _enhanced_interest_ceiling_cents(
    principal_cents: int,
    rate_bps: int,
    uplift_bps: int,
    days_post_expiry: int,
    bps_denominator: int,
    days_per_year: int,
) -> int:
    return (principal_cents * (rate_bps + uplift_bps) * days_post_expiry) // (bps_denominator * days_per_year)


def _check_mode_fields(arguments: dict[str, Any], mode: str) -> None:
    allowed = frozenset({"mode", *_FIELDS[mode].keys()})
    extra = sorted(set(arguments.keys()) - allowed)
    if extra:
        raise ValueError(f"Unexpected field(s) for mode {mode}: {', '.join(extra)}.")
    for k, v in arguments.items():
        if v is None:
            raise ValueError(f"Omit optional field {k} instead of passing null.")


def _eval_arbitration_deadlines(arguments: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    arb = facts["arbitration_deadlines"]
    arb_law_from = str(arb["law_from"])
    action_type = req_enum(arguments, "action_type", ACTION_TYPES)
    if "event_date" not in arguments:
        raise ValueError("event_date is required.")
    event_date = _parse_bounded_date(arguments.get("event_date"), "event_date", arb_law_from)
    filing_date: date | None = None
    if "filing_date" in arguments:
        filing_date = _parse_bounded_date(arguments.get("filing_date"), "filing_date", arb_law_from)
        if filing_date < event_date:
            raise ValueError("filing_date must be on or after event_date.")
    sch2_opted_in = req_bool(arguments, "sch2_opted_in", default=False)

    table = arb[action_type]
    limit_value = int(table["limit_value"])
    limit_unit = str(table["limit_unit"])
    statutory_ref = str(table["statutory_ref"])
    requires_opt_in = bool(table.get("requires_opt_in", False))

    if requires_opt_in and not sch2_opted_in:
        return {
            "ok": True,
            "mode": "arbitration_deadlines",
            "rule_id": "cap609.arbitration_deadlines",
            "action_type": action_type,
            "statutory_ref": statutory_ref,
            "event_date": event_date.isoformat(),
            "filing_date": filing_date.isoformat() if filing_date else None,
            "sch2_opted_in": False,
            "available": False,
            "limit_value": limit_value,
            "limit_unit": limit_unit,
            "deadline_date": None,
            "on_time": None,
            "days_remaining_or_overdue": None,
            "reason_code": "sch2_not_opted_in",
            "verification_tier": TIER3,
            "lean_theorems": list(ARB_LEAN_THEOREMS),
            "fact_provenance": [fact_pin_for(FACT_FILE)],
            "notes": [
                "Cap. 609 Schedule 2 section 6 appeal on a question of law is unavailable unless the parties opted in."
            ],
        }

    deadline_date = (
        _add_months(event_date, limit_value)
        if limit_unit == "months"
        else event_date + timedelta(days=limit_value)
    )
    on_time: bool | None = None
    days_remaining_or_overdue: int | None = None
    if filing_date is not None:
        days_remaining_or_overdue = (deadline_date - filing_date).days
        on_time = filing_date <= deadline_date

    notes = [
        "Calendar-day/month calculation only; Cap. 1 s. 71(1)(b) Sunday/public-holiday rollover is not applied."
    ]
    if action_type == "set_aside_enforcement_order":
        notes.append("Service outside Hong Kong may carry a longer court-directed period under RHC O. 73 r. 10(6).")
    elif requires_opt_in:
        notes.append("Court leave under Sch. 2 s. 6(4) or all-party consent is still required.")

    return {
        "ok": True,
        "mode": "arbitration_deadlines",
        "rule_id": "cap609.arbitration_deadlines",
        "action_type": action_type,
        "statutory_ref": statutory_ref,
        "event_date": event_date.isoformat(),
        "filing_date": filing_date.isoformat() if filing_date else None,
        "sch2_opted_in": sch2_opted_in,
        "available": True,
        "limit_value": limit_value,
        "limit_unit": limit_unit,
        "deadline_date": deadline_date.isoformat(),
        "on_time": on_time,
        "days_remaining_or_overdue": days_remaining_or_overdue,
        "reason_code": "eligible",
        "verification_tier": TIER3,
        "lean_theorems": list(ARB_LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
        "notes": notes,
    }


def _eval_sanctioned_offer_o22(arguments: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    o22 = facts["sanctioned_offer_o22"]
    o22_law_from = str(o22["law_from"])
    acceptance_window_days = int(o22["acceptance_window_days"])
    enhanced_uplift_bps = int(o22["enhanced_interest_uplift_bps"])
    default_judgment_rate_bps = int(o22["default_judgment_rate_bps"])
    basis_days_per_year = int(o22["basis_days_per_year"])
    bps_denominator = int(o22["bps_denominator"])
    default_rate_note = str(o22["default_judgment_rate_note"])

    offeror = req_enum(arguments, "offeror", OFFERORS)
    court = req_enum(arguments, "court", COURTS, default="high_court")
    if "offer_date" not in arguments:
        raise ValueError("offer_date is required.")
    offer_date = _parse_bounded_date(arguments.get("offer_date"), "offer_date", o22_law_from)
    offer_cents = req_int(arguments, "offer_cents", min_val=0, max_val=MAX_CENTS)
    judgment_cents = req_int(arguments, "judgment_cents", min_val=0, max_val=MAX_CENTS)
    days_before_trial = req_int(arguments, "days_before_trial", min_val=0, max_val=MAX_DAYS)
    rate_defaulted = "judgment_rate_bps" not in arguments
    judgment_rate_bps = req_int(
        arguments,
        "judgment_rate_bps",
        default=default_judgment_rate_bps,
        min_val=0,
        max_val=MAX_RATE_BPS,
    )
    days_post_expiry = req_int(arguments, "days_post_expiry", default=0, min_val=0, max_val=MAX_DAYS)
    costs_principal_cents = req_int(arguments, "costs_principal_cents", default=0, min_val=0, max_val=MAX_CENTS)

    ref_key = f"{court}_{'plaintiff' if offeror == 'plaintiff_offer' else 'defendant'}_ref"
    statutory_ref = str(o22[ref_key])

    latest_acceptance_date = offer_date + timedelta(days=acceptance_window_days)
    court_leave_required = days_before_trial < acceptance_window_days

    if offeror == "plaintiff_offer":
        triggered = judgment_cents >= offer_cents
        enhanced_interest_judgment = (
            _enhanced_interest_ceiling_cents(
                judgment_cents, judgment_rate_bps, enhanced_uplift_bps, days_post_expiry, bps_denominator, basis_days_per_year
            )
            if triggered
            else 0
        )
    else:
        triggered = judgment_cents <= offer_cents
        enhanced_interest_judgment = 0

    enhanced_interest_costs = (
        _enhanced_interest_ceiling_cents(
            costs_principal_cents, judgment_rate_bps, enhanced_uplift_bps, days_post_expiry, bps_denominator, basis_days_per_year
        )
        if triggered
        else 0
    )
    enhanced_rate_bps_cap = (judgment_rate_bps + enhanced_uplift_bps) if triggered else 0
    total_interest_ceiling = enhanced_interest_judgment + enhanced_interest_costs

    notes = [
        "Enhanced interest ceiling is judgment_rate_bps + 1000 bps (up to 10% above judgment rate) on an ACT/365 floor basis; applies to money sums excluding interest, with indemnity costs and enhanced interest running from the latest acceptance date.",
        "The court may decline to make an O. 22 costs/interest order if it considers doing so unjust.",
    ]
    if rate_defaulted:
        notes.append(default_rate_note)
    if court_leave_required:
        notes.append(
            "Offer made fewer than 28 days before trial requires court leave to accept unless the parties agree on liability for costs (O. 22 rr. 15-16)."
        )

    return {
        "ok": True,
        "mode": "sanctioned_offer_o22",
        "rule_id": "rhc_rdc_o22.sanctioned_offer",
        "court": court,
        "offeror": offeror,
        "statutory_ref": statutory_ref,
        "offer_date": offer_date.isoformat(),
        "latest_acceptance_date": latest_acceptance_date.isoformat(),
        "acceptance_window_days": acceptance_window_days,
        "days_before_trial": days_before_trial,
        "court_leave_required_to_accept": court_leave_required,
        "offer_cents": offer_cents,
        "judgment_cents": judgment_cents,
        "triggered": triggered,
        "indemnity_costs_eligible": triggered,
        "judgment_rate_bps": judgment_rate_bps,
        "enhanced_rate_bps_cap": enhanced_rate_bps_cap,
        "days_post_expiry": days_post_expiry,
        "costs_principal_cents": costs_principal_cents,
        "enhanced_interest_on_judgment_cents": enhanced_interest_judgment,
        "enhanced_interest_on_costs_cents": enhanced_interest_costs,
        "total_enhanced_interest_ceiling_cents": total_interest_ceiling,
        "verification_tier": TIER3,
        "lean_theorems": list(O22_LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
        "notes": notes,
    }


def eval_cap609_arbitration_o22(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be a JSON object.")
    mode = req_enum(arguments, "mode", MODES)
    _check_mode_fields(arguments, mode)
    facts = load_fact_json(FACT_FILE)
    if mode == "arbitration_deadlines":
        return _eval_arbitration_deadlines(arguments, facts)
    return _eval_sanctioned_offer_o22(arguments, facts)


HANDLERS = {TOOL: eval_cap609_arbitration_o22}
