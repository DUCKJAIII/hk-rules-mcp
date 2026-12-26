"""Cap. 559 Trade Marks & Cap. 514 Patents statutory deadlines, renewals, and fee schedules."""

from __future__ import annotations

from calendar import monthrange
from datetime import date
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "statutes"
TOOL = "hk_cap559_cap514_ip_eval"
FACT_FILE = "facts/cap559_cap514_ip_deadlines.json"

FIRST_DATE = "1990-01-01"
LAST_DATE = "2099-12-31"
TIER3 = "tier3_lean4_proved"

MODES = (
    "trademark_renewal",
    "trademark_deadlines",
    "patent_renewal",
    "patent_deadlines",
)
TM_DEADLINE_KINDS = ("opposition", "non_use_revocation", "paris_priority")
PATENT_KINDS = ("standard", "short_term")
PATENT_DEADLINE_KINDS = ("request_to_record", "request_for_registration_grant", "paris_priority")

TM_RENEWAL_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IP.TradeMarksPatents.ip_add_months_monotone",
    "HKRules.Rules.IP.TradeMarksPatents.tm_renewal_window_order",
    "HKRules.Rules.IP.TradeMarksPatents.tm_renewal_fee_class_monotone",
    "HKRules.Rules.IP.TradeMarksPatents.tm_restoration_strictly_exceeds_late_renewal",
    "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified",
)
TM_DEADLINE_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IP.TradeMarksPatents.ip_add_months_monotone",
    "HKRules.Rules.IP.TradeMarksPatents.tm_opposition_extension_never_shortens",
    "HKRules.Rules.IP.TradeMarksPatents.tm_non_use_revocation_exclusive_of_protected",
    "HKRules.Rules.IP.TradeMarksPatents.ip_paris_priority_patent_longer_than_tm",
    "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified",
)
PATENT_RENEWAL_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IP.TradeMarksPatents.ip_add_months_monotone",
    "HKRules.Rules.IP.TradeMarksPatents.patent_standard_fee_band_monotone",
    "HKRules.Rules.IP.TradeMarksPatents.patent_short_term_fee_exceeds_max_standard",
    "HKRules.Rules.IP.TradeMarksPatents.patent_window_order",
    "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified",
)
PATENT_DEADLINE_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.IP.TradeMarksPatents.ip_add_months_monotone",
    "HKRules.Rules.IP.TradeMarksPatents.patent_grant_deadline_uses_max_anchor",
    "HKRules.Rules.IP.TradeMarksPatents.ip_paris_priority_patent_longer_than_tm",
    "HKRules.Rules.IP.TradeMarksPatents.ip_statutory_constants_verified",
)

_DAY = {"type": "string", "format": "date"}
_FIELDS: dict[str, dict[str, Any]] = {
    "trademark_renewal": {
        "filing_date": {**_DAY, "description": "Deemed registration date (Cap. 559 s. 48 filing date)."},
        "action_date": {**_DAY, "description": "Date renewal or restoration request is filed."},
        "class_count": {"type": "integer", "minimum": 1, "maximum": 45, "description": "Number of Nice classes (default 1)."},
        "renewal_cycle": {"type": "integer", "minimum": 1, "maximum": 20, "description": "10-year renewal cycle number (1 = year 10, default 1)."},
    },
    "trademark_deadlines": {
        "deadline_kind": {"type": "string", "enum": list(TM_DEADLINE_KINDS), "description": "opposition, non_use_revocation, or paris_priority."},
        "anchor_date": {**_DAY, "description": "Publication date (opposition), actual registration date (non-use), or first filing date (Paris priority)."},
        "action_date": {**_DAY, "description": "Date opposition, revocation application, or HK filing is submitted."},
        "extension_granted": {"type": "boolean", "description": "True if once-only 2-month opposition extension was granted (Cap. 559A r. 16(4))."},
    },
    "patent_renewal": {
        "patent_kind": {"type": "string", "enum": list(PATENT_KINDS), "description": "standard (20y max) or short_term (8y max)."},
        "filing_date": {**_DAY, "description": "Deemed filing date (standard) or filing date (short-term)."},
        "action_date": {**_DAY, "description": "Date renewal fee or restoration request (Form P12) is filed."},
        "renewal_year": {"type": "integer", "minimum": 4, "maximum": 20, "description": "Maintenance year being renewed: 4..20 for standard; 5 (or omit) for short_term."},
    },
    "patent_deadlines": {
        "deadline_kind": {"type": "string", "enum": list(PATENT_DEADLINE_KINDS), "description": "request_to_record, request_for_registration_grant, or paris_priority."},
        "anchor_date": {**_DAY, "description": "Designated publication date (s. 15), grant date (s. 23), or earliest convention filing date (ss. 98, 110)."},
        "secondary_anchor_date": {**_DAY, "description": "Optional HK publication date of request to record for request_for_registration_grant (s. 23 uses the later date)."},
        "action_date": {**_DAY, "description": "Date request or HK patent application is filed."},
    },
}
_REQUIRED: dict[str, tuple[str, ...]] = {
    "trademark_renewal": ("filing_date", "action_date"),
    "trademark_deadlines": ("deadline_kind", "anchor_date", "action_date"),
    "patent_renewal": ("patent_kind", "filing_date", "action_date"),
    "patent_deadlines": ("deadline_kind", "anchor_date", "action_date"),
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": TOOL,
        "description": (
            "Hong Kong Cap. 559 Trade Marks & Cap. 514 Patents statutory deadlines, renewals, and official IPD fees "
            "(integer HK cents). Supports trademark_renewal (10y cycle, 6m grace, 6m restoration), trademark_deadlines "
            "(3m+2m opposition, 3y non-use revocation s. 52(2)(a), 6m Paris priority s. 41), patent_renewal (standard 20y "
            "annual years 4-20, short-term 8y 4y+4y, 6m grace, 18m restoration), and patent_deadlines (6m record s. 15, "
            "6m grant s. 23 using later anchor, 12m Paris priority ss. 98/110)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": "Evaluation mode. Fields belonging to another mode are rejected.",
                },
                **{key: schema for fields in _FIELDS.values() for key, schema in fields.items()},
            },
            "required": ["mode"],
            "additionalProperties": False,
        },
    }
]


def _req_bounded_date(arguments: dict[str, Any], field: str) -> date:
    raw = arguments.get(field)
    day = req_iso_date(raw, field)
    if not (FIRST_DATE <= raw <= LAST_DATE):
        raise ValueError(f"{field} must use YYYY-MM-DD between {FIRST_DATE} and {LAST_DATE}.")
    return day


def _add_months(day: date, months: int) -> date:
    if months < 0:
        raise ValueError("months must be non-negative")
    index = day.year * 12 + (day.month - 1) + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def _eval_trademark_renewal(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    tm = facts["trademarks"]
    fees = tm["fees_cents"]
    filing = _req_bounded_date(args, "filing_date")
    action = _req_bounded_date(args, "action_date")
    if action < filing:
        raise ValueError("action_date must not precede filing_date.")
    class_count = req_int(args, "class_count", default=1, min_val=1, max_val=tm["max_classes"])
    renewal_cycle = req_int(args, "renewal_cycle", default=1, min_val=1, max_val=tm["max_renewal_cycle"])

    term_months = tm["term_months"]
    open_before = tm["renewal_open_before_months"]
    grace_months = tm["grace_after_expiry_months"]
    restore_months = tm["restoration_after_removal_months"]

    total_term = term_months * renewal_cycle
    window_open = _add_months(filing, total_term - open_before)
    expiry = _add_months(filing, total_term)
    grace_deadline = _add_months(filing, total_term + grace_months)
    restoration_deadline = _add_months(filing, total_term + grace_months + restore_months)

    addl_classes = class_count - 1
    if action < window_open:
        status = "too_early"
        base_fee = 0
        surcharge = 0
        section_ref = "Cap. 559A r. 32"
        requires_just = False
    elif action <= expiry:
        status = "on_time"
        base_fee = fees["renewal_first_class"] + addl_classes * fees["renewal_additional_class"]
        surcharge = 0
        section_ref = "Cap. 559 ss. 49-50; Cap. 559A r. 32"
        requires_just = False
    elif action <= grace_deadline:
        status = "late_grace"
        base_fee = fees["renewal_first_class"] + addl_classes * fees["renewal_additional_class"]
        surcharge = fees["late_renewal_surcharge"]
        section_ref = "Cap. 559 s. 50; Cap. 559A r. 32(3)"
        requires_just = False
    elif action <= restoration_deadline:
        status = "restoration_window"
        base_fee = fees["restoration_first_class"] + addl_classes * fees["restoration_additional_class"]
        surcharge = 0
        section_ref = "Cap. 559 s. 50; Cap. 559A rr. 34-35"
        requires_just = True
    else:
        status = "removed_irrecoverable"
        base_fee = 0
        surcharge = 0
        section_ref = "Cap. 559A rr. 34-35"
        requires_just = False

    return {
        "rule_id": "cap559.trademark_renewal",
        "regime_applied": "cap559_cap559a_renewal_restoration",
        "filing_date": filing.isoformat(),
        "action_date": action.isoformat(),
        "class_count": class_count,
        "renewal_cycle": renewal_cycle,
        "renewal_window_open": window_open.isoformat(),
        "expiry_date": expiry.isoformat(),
        "grace_deadline": grace_deadline.isoformat(),
        "restoration_deadline": restoration_deadline.isoformat(),
        "status": status,
        "requires_just_circumstances": requires_just,
        "base_fee_cents": base_fee,
        "surcharge_cents": surcharge,
        "total_fee_cents": base_fee + surcharge,
        "section_ref": section_ref,
        "verification_tier": TIER3,
        "lean_theorems": list(TM_RENEWAL_THEOREMS),
    }


def _eval_trademark_deadlines(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    tm = facts["trademarks"]
    kind = req_enum(args, "deadline_kind", TM_DEADLINE_KINDS)
    anchor = _req_bounded_date(args, "anchor_date")
    action = _req_bounded_date(args, "action_date")
    if action < anchor:
        raise ValueError("action_date must not precede anchor_date.")
    has_ext_arg = "extension_granted" in args
    ext_granted = req_bool(args, "extension_granted", default=False)
    if has_ext_arg and kind != "opposition":
        raise ValueError("extension_granted applies only to deadline_kind='opposition'.")

    if kind == "opposition":
        base_deadline = _add_months(anchor, tm["opposition_months"])
        ext_deadline = _add_months(anchor, tm["opposition_months"] + tm["opposition_extension_months"])
        effective_deadline = ext_deadline if ext_granted else base_deadline
        within = action <= effective_deadline
        status = "timely" if within else "out_of_time"
        section_ref = "Cap. 559A r. 16(4)" if ext_granted else "Cap. 559A r. 16(1)"
        extended_out: str | None = ext_deadline.isoformat()
    elif kind == "non_use_revocation":
        base_deadline = _add_months(anchor, tm["non_use_revocation_months"])
        effective_deadline = base_deadline
        within = action <= base_deadline
        status = "protected_non_use_window" if within else "revocation_eligible"
        section_ref = "Cap. 559 ss. 52(2)(a), 52(8)"
        extended_out = None
    else:
        base_deadline = _add_months(anchor, tm["paris_priority_months"])
        effective_deadline = base_deadline
        within = action <= base_deadline
        status = "priority_valid" if within else "priority_lost"
        section_ref = "Cap. 559 s. 41"
        extended_out = None

    return {
        "rule_id": "cap559.trademark_deadlines",
        "regime_applied": f"cap559_{kind}",
        "deadline_kind": kind,
        "anchor_date": anchor.isoformat(),
        "action_date": action.isoformat(),
        "extension_granted": ext_granted if kind == "opposition" else False,
        "base_deadline": base_deadline.isoformat(),
        "extended_deadline": extended_out,
        "effective_deadline": effective_deadline.isoformat(),
        "within_window": within,
        "status": status,
        "section_ref": section_ref,
        "verification_tier": TIER3,
        "lean_theorems": list(TM_DEADLINE_THEOREMS),
    }


def _standard_patent_fee_cents(renewal_year: int, fees: dict[str, int]) -> int:
    if renewal_year <= 10:
        return fees["standard_years_4_to_10"]
    if renewal_year <= 15:
        return fees["standard_years_11_to_15"]
    return fees["standard_years_16_to_20"]


def _eval_patent_renewal(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    pat = facts["patents"]
    fees = pat["fees_cents"]
    patent_kind = req_enum(args, "patent_kind", PATENT_KINDS)
    filing = _req_bounded_date(args, "filing_date")
    action = _req_bounded_date(args, "action_date")
    if action < filing:
        raise ValueError("action_date must not precede filing_date.")

    if patent_kind == "standard":
        if "renewal_year" not in args:
            raise ValueError("renewal_year (4..20) is required for standard patents.")
        renewal_year = req_int(
            args,
            "renewal_year",
            min_val=pat["standard_first_renewal_year"],
            max_val=pat["standard_last_renewal_year"],
        )
        max_term_date = _add_months(filing, pat["standard_max_months"])
        renewal_fee = _standard_patent_fee_cents(renewal_year, fees)
        due_months = (renewal_year - 1) * 12
        base_section = "Cap. 514 s. 39; Cap. 514C Sch. 2"
        restore_section = "Cap. 514 s. 40(1); Cap. 514C Sch. 2"
    else:
        expected_year = pat["short_term_renewal_year"]
        renewal_year = req_int(args, "renewal_year", default=expected_year, min_val=expected_year, max_val=expected_year)
        max_term_date = _add_months(filing, pat["short_term_max_months"])
        renewal_fee = fees["short_term_renewal"]
        due_months = (renewal_year - 1) * 12
        base_section = "Cap. 514 s. 126; Cap. 514C Sch. 2"
        restore_section = "Cap. 514 ss. 127, 40(1); Cap. 514C Sch. 2"

    window_open = _add_months(filing, due_months - pat["renewal_open_before_months"])
    due_date = _add_months(filing, due_months)
    grace_deadline = _add_months(filing, due_months + pat["grace_after_due_months"])
    # Under Cap. 514 s. 40(1) (and s. 127 for short-term), 18 months runs from date patent ceased to have effect (due_date).
    restoration_deadline = _add_months(filing, due_months + pat["restoration_after_lapse_months"])

    if action < window_open:
        status = "too_early"
        base_fee = 0
        surcharge = 0
        restore_app_fee = 0
        section_ref = base_section
        requires_all_care = False
    elif action <= due_date:
        status = "on_time"
        base_fee = renewal_fee
        surcharge = 0
        restore_app_fee = 0
        section_ref = base_section
        requires_all_care = False
    elif action <= grace_deadline:
        status = "late_grace"
        base_fee = renewal_fee
        surcharge = fees["late_payment_surcharge"]
        restore_app_fee = 0
        section_ref = base_section
        requires_all_care = False
    elif action <= restoration_deadline:
        status = "restoration_window"
        base_fee = renewal_fee
        surcharge = fees["late_payment_surcharge"]
        restore_app_fee = fees["restoration_application_p12"]
        section_ref = restore_section
        requires_all_care = True
    else:
        status = "lapsed_irrecoverable"
        base_fee = 0
        surcharge = 0
        restore_app_fee = 0
        section_ref = restore_section
        requires_all_care = False

    return {
        "rule_id": "cap514.patent_renewal",
        "regime_applied": f"cap514_{patent_kind}_renewal",
        "patent_kind": patent_kind,
        "filing_date": filing.isoformat(),
        "action_date": action.isoformat(),
        "renewal_year": renewal_year,
        "renewal_window_open": window_open.isoformat(),
        "due_date": due_date.isoformat(),
        "grace_deadline": grace_deadline.isoformat(),
        "restoration_deadline": restoration_deadline.isoformat(),
        "max_term_date": max_term_date.isoformat(),
        "status": status,
        "requires_all_reasonable_care": requires_all_care,
        "base_fee_cents": base_fee,
        "surcharge_cents": surcharge,
        "restoration_app_fee_cents": restore_app_fee,
        "total_fee_cents": base_fee + surcharge + restore_app_fee,
        "section_ref": section_ref,
        "verification_tier": TIER3,
        "lean_theorems": list(PATENT_RENEWAL_THEOREMS),
    }


def _eval_patent_deadlines(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    pat = facts["patents"]
    kind = req_enum(args, "deadline_kind", PATENT_DEADLINE_KINDS)
    anchor = _req_bounded_date(args, "anchor_date")
    has_secondary = "secondary_anchor_date" in args
    if has_secondary and kind != "request_for_registration_grant":
        raise ValueError("secondary_anchor_date applies only to deadline_kind='request_for_registration_grant'.")
    secondary = _req_bounded_date(args, "secondary_anchor_date") if has_secondary else None
    action = _req_bounded_date(args, "action_date")

    effective_anchor = max(anchor, secondary) if secondary is not None else anchor
    earliest_anchor = min(anchor, secondary) if secondary is not None else anchor
    if action < earliest_anchor:
        raise ValueError("action_date must not precede the earliest anchor date.")

    if kind == "request_to_record":
        deadline = _add_months(effective_anchor, pat["request_to_record_months"])
        within = action <= deadline
        status = "timely" if within else "out_of_time"
        section_ref = "Cap. 514 s. 15(1)"
    elif kind == "request_for_registration_grant":
        deadline = _add_months(effective_anchor, pat["request_for_grant_months"])
        within = action <= deadline
        status = "timely" if within else "out_of_time"
        section_ref = "Cap. 514 s. 23(1)"
    else:
        deadline = _add_months(effective_anchor, pat["paris_priority_months"])
        within = action <= deadline
        status = "priority_valid" if within else "priority_lost"
        section_ref = "Cap. 514 ss. 98, 110"

    return {
        "rule_id": "cap514.patent_deadlines",
        "regime_applied": f"cap514_{kind}",
        "deadline_kind": kind,
        "anchor_date": anchor.isoformat(),
        "secondary_anchor_date": secondary.isoformat() if secondary is not None else None,
        "effective_anchor_date": effective_anchor.isoformat(),
        "action_date": action.isoformat(),
        "deadline": deadline.isoformat(),
        "within_window": within,
        "status": status,
        "section_ref": section_ref,
        "verification_tier": TIER3,
        "lean_theorems": list(PATENT_DEADLINE_THEOREMS),
    }


_EVALUATORS = {
    "trademark_renewal": _eval_trademark_renewal,
    "trademark_deadlines": _eval_trademark_deadlines,
    "patent_renewal": _eval_patent_renewal,
    "patent_deadlines": _eval_patent_deadlines,
}


def handle_cap559_cap514_ip_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be a JSON object.")
    mode = req_enum(arguments, "mode", MODES)
    allowed = {"mode", *_FIELDS[mode]}
    extra = set(arguments.keys()) - allowed
    if extra:
        raise ValueError(f"Unknown or inapplicable fields for {mode}: {', '.join(sorted(extra))}.")
    if any(v is None for v in arguments.values()):
        raise ValueError("Omit optional fields instead of passing null.")
    missing = [k for k in _REQUIRED[mode] if k not in arguments]
    if missing:
        raise ValueError(f"Missing required fields for {mode}: {', '.join(missing)}.")
    facts = load_fact_json(FACT_FILE)
    result = _EVALUATORS[mode](arguments, facts)
    return {
        "ok": True,
        "mode": mode,
        **result,
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS = {TOOL: handle_cap559_cap514_ip_eval}
