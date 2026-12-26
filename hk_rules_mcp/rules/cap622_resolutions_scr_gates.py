"""Clean-room Cap. 622 Parts 9 & 12 Resolutions, Short-Notice Consent & SCR Gates Evaluator.

Covers:
- Ordinary resolutions (s. 563: strictly > 50% of votes cast)
- Special resolutions (s. 564: >= 75% of votes cast + s. 564(4) notice intent; s. 622: 15-day filing + Level 3 / HK$300 daily fine)
- Written resolutions (ss. 548(6), 556, 558, 559: unanimity of eligible members, 28-day inclusive lapse,
  15-day post-passage notice, bar on resolutions requiring special notice)
- General meeting notice & short-notice consent (s. 571(1)-(3): 21d AGM / 14d limited GM / 7d unlimited GM,
  100% AGM vs. majority-in-number & >= 95% voting rights GM; s. 578(1)-(3) special notice: 28d company,
  simultaneous with meeting notice under s. 578(2) or >= 14d notice/advertisement under s. 578(3))
- Significant Controllers Register (Part 12 Div. 2A ss. 653A-653ZC, Sch. 5A; eff. 2018-03-01):
  listed-company exemption (s. 653A), > 25% control test, 7-day entry/notice windows, 1-month response window,
  6-year retention floor, Level 4 HK$25,000 + HK$700/day continuing default fine ceiling.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "statutes"
FACT_FILE = "facts/cap622_resolutions_scr_gates.json"
RULE_ID = "companies.cap622.resolutions_scr_gates"
VERIFICATION_TIER = "tier3_lean4_proved"

MODES = (
    "ordinary_resolution",
    "special_resolution",
    "written_resolution",
    "meeting_notice",
    "scr_gate",
)

MEETING_TYPES = (
    "agm",
    "gm_limited",
    "gm_unlimited",
)

SCR_NOTICE_TYPES = (
    "none",
    "company_scr_register",
    "company_scr_investigation",
    "addressee_s653za",
)

MAX_COUNT = 10**12
MAX_DAYS = 36500

STATUTORY_CUTOFFS: dict[str, str] = {
    "cap622_part12_commencement": "2014-03-03",
    "cap622_scr_commencement": "2018-03-01",
}

LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Corporate.ResolutionsScr.ordinary_majority_strict_50pct",
    "HKRules.Rules.Corporate.ResolutionsScr.special_majority_75pct",
    "HKRules.Rules.Corporate.ResolutionsScr.short_notice_agm_requires_unanimity",
    "HKRules.Rules.Corporate.ResolutionsScr.short_notice_gm_95pct_and_headcount",
    "HKRules.Rules.Corporate.ResolutionsScr.written_resolution_28day_lapse_inclusive",
    "HKRules.Rules.Corporate.ResolutionsScr.sr_filing_15day_and_level3_penalty",
    "HKRules.Rules.Corporate.ResolutionsScr.special_notice_28d_company_14d_member",
    "HKRules.Rules.Corporate.ResolutionsScr.scr_25pct_strict_boundary",
    "HKRules.Rules.Corporate.ResolutionsScr.scr_7day_and_1month_windows",
    "HKRules.Rules.Corporate.ResolutionsScr.scr_level4_penalty_monotone",
)

_ALLOWED_KEYS = frozenset(
    {
        "mode",
        "governing_date",
        "meeting_type",
        "articles_notice_days",
        "notice_days_given",
        "total_members",
        "consenting_members",
        "total_voting_rights",
        "consenting_voting_rights",
        "votes_for",
        "votes_against",
        "special_resolution_notice_specified",
        "requires_special_notice",
        "special_notice_with_meeting_notice",
        "special_notice_to_company_days",
        "special_notice_to_members_days",
        "circulation_date",
        "articles_written_period_days",
        "eligible_members_total",
        "eligible_members_agreed",
        "passed_date",
        "post_passage_notice_date",
        "is_special_resolution_type",
        "sr_filing_date",
        "is_listed_company",
        "shares_held",
        "total_shares",
        "voting_rights_held",
        "has_board_majority_right",
        "has_significant_influence",
        "scr_trigger_date",
        "scr_entry_date",
        "scr_notice_date",
        "scr_response_date",
        "scr_ceased_date",
        "scr_notice_type",
        "scr_default_days",
    }
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap622_resolutions_scr_eval",
        "description": (
            "Evaluates Hong Kong Companies Ordinance (Cap. 622) Parts 9 & 12 gates using exact integer "
            "arithmetic (0 floats): ordinary (>50%, s. 563) and special (>=75%, s. 564) resolutions, "
            "AGM (21d) / GM limited (14d) / GM unlimited (7d) notice & short-notice consent (100% AGM "
            "vs. majority-in-number & >=95% votes GM, s. 571(3)), s. 578(1)-(3) special notice (28d company, "
            "simultaneous under s. 578(2) or >=14d under s. 578(3)), written resolution unanimity & 28-day "
            "inclusive lapse (ss. 548(6), 556, 558, 559), 15-day special-resolution filing with Level 3 + "
            "HK$300/day ceiling (s. 622), and Significant Controllers Register (SCR, Div. 2A ss. 653A-653ZC, "
            "Sch. 5A): >25% control, 7d entry/notice windows, 1m response window, 6y retention, and Level 4 "
            "HK$25,000 + HK$700/day ceiling."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": list(MODES),
                    "description": (
                        "Evaluation track: 'ordinary_resolution', 'special_resolution', "
                        "'written_resolution', 'meeting_notice', or 'scr_gate'."
                    ),
                },
                "governing_date": {
                    "type": "string",
                    "description": "Governing / event date (canonical YYYY-MM-DD, >= 2014-03-03).",
                },
                "meeting_type": {
                    "type": "string",
                    "enum": list(MEETING_TYPES),
                    "default": "gm_limited",
                    "description": "General meeting type under s. 571: 'agm', 'gm_limited', or 'gm_unlimited'.",
                },
                "articles_notice_days": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_DAYS,
                    "default": 0,
                    "description": "Longer notice period required by articles (s. 571(2)).",
                },
                "notice_days_given": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_DAYS,
                    "default": 0,
                    "description": "Actual clear notice days given for the meeting.",
                },
                "total_members": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Total members entitled to attend and vote (s. 571(3)).",
                },
                "consenting_members": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Members consenting to short notice (s. 571(3)).",
                },
                "total_voting_rights": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Total voting rights for s. 571(3) short-notice or Sch. 5A SCR test.",
                },
                "consenting_voting_rights": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Voting rights held by members consenting to short notice (s. 571(3)).",
                },
                "votes_for": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Votes cast in favour of the resolution (ss. 563-564).",
                },
                "votes_against": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Votes cast against the resolution (ss. 563-564).",
                },
                "special_resolution_notice_specified": {
                    "type": "boolean",
                    "default": True,
                    "description": "True if notice specified intention to propose as special resolution (s. 564(4)).",
                },
                "requires_special_notice": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if statutory special notice applies (e.g., Part 9 auditor / s. 462 director removal).",
                },
                "special_notice_with_meeting_notice": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if company gave special notice with meeting notice (s. 578(2)); false applies s. 578(3) >= 14d.",
                },
                "special_notice_to_company_days": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_DAYS,
                    "default": 0,
                    "description": "Days before meeting that s. 578(1) special notice was given to company (>= 28).",
                },
                "special_notice_to_members_days": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_DAYS,
                    "default": 0,
                    "description": "Days before meeting that company gave special notice to members under s. 578(3) (>= 14).",
                },
                "circulation_date": {
                    "type": "string",
                    "description": "Written resolution circulation date (canonical YYYY-MM-DD; Day 1 under s. 558).",
                },
                "articles_written_period_days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_DAYS,
                    "default": 28,
                    "description": "Period for agreeing to written resolution under articles (defaults to 28 days under s. 558).",
                },
                "eligible_members_total": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Total eligible members for a written resolution (s. 556).",
                },
                "eligible_members_agreed": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Eligible members who signified agreement (s. 556).",
                },
                "passed_date": {
                    "type": "string",
                    "description": "Date resolution was passed (canonical YYYY-MM-DD).",
                },
                "post_passage_notice_date": {
                    "type": "string",
                    "description": "Date company notified members & auditor of passed written resolution (s. 559, <= 15d).",
                },
                "is_special_resolution_type": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if a written resolution is a special resolution requiring s. 622 15-day filing.",
                },
                "sr_filing_date": {
                    "type": "string",
                    "description": "Date special resolution was delivered to Registrar (s. 622, <= 15d).",
                },
                "is_listed_company": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if listed on a recognized stock market (excluded from applicable company under s. 653A).",
                },
                "shares_held": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Shares held for Schedule 5A >25% significant control check.",
                },
                "total_shares": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Total issued shares for Schedule 5A >25% significant control check.",
                },
                "voting_rights_held": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_COUNT,
                    "default": 0,
                    "description": "Voting rights held for Schedule 5A >25% significant control check.",
                },
                "has_board_majority_right": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if holding right to appoint/remove majority of board (Sch. 5A Condition 3).",
                },
                "has_significant_influence": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if exercising significant influence or control (Sch. 5A Condition 4/5).",
                },
                "scr_trigger_date": {
                    "type": "string",
                    "description": "Date particulars confirmed or knowledge acquired for 7-day SCR clock (ss. 653J/K/P/T).",
                },
                "scr_entry_date": {
                    "type": "string",
                    "description": "Date particulars were entered in SCR (ss. 653J/K, <= 7d).",
                },
                "scr_notice_date": {
                    "type": "string",
                    "description": "Date SCR investigation/change notice was given (ss. 653P/T, <= 7d).",
                },
                "scr_response_date": {
                    "type": "string",
                    "description": "Date addressee complied with SCR notice (ss. 653Q/R/U, <= 1 calendar month).",
                },
                "scr_ceased_date": {
                    "type": "string",
                    "description": "Date person ceased to be a significant controller (s. 653L 6-year retention anchor).",
                },
                "scr_notice_type": {
                    "type": "string",
                    "enum": list(SCR_NOTICE_TYPES),
                    "default": "company_scr_register",
                    "description": "SCR default penalty regime: company continuing offence vs. s. 653ZA addressee offence.",
                },
                "scr_default_days": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_DAYS,
                    "default": 0,
                    "description": "Optional explicit continuing default days for SCR fine ceiling calculation.",
                },
            },
            "required": ["mode", "governing_date"],
            "additionalProperties": False,
        },
    }
]


def _is_leap_year(year: int) -> bool:
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def _days_in_month(year: int, month: int) -> int:
    if month in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if month in (4, 6, 9, 11):
        return 30
    return 29 if _is_leap_year(year) else 28


def _add_calendar_months_clamped(d: dt.date, months: int) -> dt.date:
    month0 = (d.month - 1) + months
    year = d.year + (month0 // 12)
    month = (month0 % 12) + 1
    day = min(d.day, _days_in_month(year, month))
    return dt.date(year, month, day)


def _iso_or_none(d: dt.date | None) -> str | None:
    return d.isoformat() if d is not None else None


def _strict_iso_date(raw: Any, field: str) -> dt.date:
    if not isinstance(raw, str):
        raise ValueError(f"{field} must be a canonical YYYY-MM-DD string.")
    parsed = req_iso_date(raw, field)
    if raw != parsed.isoformat():
        raise ValueError(f"{field} must be a canonical YYYY-MM-DD string without surrounding whitespace.")
    return parsed


def _opt_date(arguments: dict[str, Any], key: str) -> dt.date | None:
    if key not in arguments or arguments[key] is None:
        return None
    return _strict_iso_date(arguments.get(key), key)


def handle_hk_cap622_resolutions_scr_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be an object.")
    unknown = sorted(set(arguments.keys()) - _ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown field(s): {unknown}")

    facts = load_fact_json(FACT_FILE)
    res_cfg = facts["resolutions"]
    notice_cfg = facts["meeting_notice"]
    scr_cfg = facts["scr"]

    part12_comm = _strict_iso_date(facts["cutoffs"]["cap622_part12_commencement"], "cap622_part12_commencement")
    scr_comm = _strict_iso_date(facts["cutoffs"]["cap622_scr_commencement"], "cap622_scr_commencement")

    mode = req_enum(arguments, "mode", MODES)
    gov_date = _strict_iso_date(arguments.get("governing_date"), "governing_date")
    if gov_date < part12_comm:
        raise ValueError(f"governing_date precedes Cap. 622 commencement ({part12_comm.isoformat()}).")

    meeting_type = req_enum(arguments, "meeting_type", MEETING_TYPES, default="gm_limited")
    articles_notice_days = req_int(arguments, "articles_notice_days", default=0, min_val=0, max_val=MAX_DAYS)
    notice_days_given = req_int(arguments, "notice_days_given", default=0, min_val=0, max_val=MAX_DAYS)
    total_members = req_int(arguments, "total_members", default=0, min_val=0, max_val=MAX_COUNT)
    consenting_members = req_int(arguments, "consenting_members", default=0, min_val=0, max_val=MAX_COUNT)
    total_voting_rights = req_int(arguments, "total_voting_rights", default=0, min_val=0, max_val=MAX_COUNT)
    consenting_voting_rights = req_int(arguments, "consenting_voting_rights", default=0, min_val=0, max_val=MAX_COUNT)
    if consenting_members > total_members:
        raise ValueError("consenting_members cannot exceed total_members.")
    if consenting_voting_rights > total_voting_rights:
        raise ValueError("consenting_voting_rights cannot exceed total_voting_rights.")

    votes_for = req_int(arguments, "votes_for", default=0, min_val=0, max_val=MAX_COUNT)
    votes_against = req_int(arguments, "votes_against", default=0, min_val=0, max_val=MAX_COUNT)
    sr_notice_specified = req_bool(arguments, "special_resolution_notice_specified", default=True)
    requires_special_notice = req_bool(arguments, "requires_special_notice", default=False)
    sn_with_meeting_notice = req_bool(arguments, "special_notice_with_meeting_notice", default=False)
    sn_to_company_days = req_int(arguments, "special_notice_to_company_days", default=0, min_val=0, max_val=MAX_DAYS)
    sn_to_members_days = req_int(arguments, "special_notice_to_members_days", default=0, min_val=0, max_val=MAX_DAYS)

    circ_date = _opt_date(arguments, "circulation_date")
    articles_wr_days = req_int(
        arguments,
        "articles_written_period_days",
        default=int(res_cfg["written_s558_lapse_days_inclusive"]),
        min_val=1,
        max_val=MAX_DAYS,
    )
    elig_total = req_int(arguments, "eligible_members_total", default=0, min_val=0, max_val=MAX_COUNT)
    elig_agreed = req_int(arguments, "eligible_members_agreed", default=0, min_val=0, max_val=MAX_COUNT)
    if elig_agreed > elig_total:
        raise ValueError("eligible_members_agreed cannot exceed eligible_members_total.")

    passed_date = _opt_date(arguments, "passed_date")
    post_notice_date = _opt_date(arguments, "post_passage_notice_date")
    is_sr_type = req_bool(arguments, "is_special_resolution_type", default=False)
    sr_filing_date = _opt_date(arguments, "sr_filing_date")

    is_listed = req_bool(arguments, "is_listed_company", default=False)
    shares_held = req_int(arguments, "shares_held", default=0, min_val=0, max_val=MAX_COUNT)
    total_shares = req_int(arguments, "total_shares", default=0, min_val=0, max_val=MAX_COUNT)
    vr_held = req_int(arguments, "voting_rights_held", default=0, min_val=0, max_val=MAX_COUNT)
    if shares_held > total_shares:
        raise ValueError("shares_held cannot exceed total_shares.")
    if vr_held > total_voting_rights:
        raise ValueError("voting_rights_held cannot exceed total_voting_rights.")

    has_board_right = req_bool(arguments, "has_board_majority_right", default=False)
    has_sig_influence = req_bool(arguments, "has_significant_influence", default=False)
    scr_trigger_date = _opt_date(arguments, "scr_trigger_date")
    scr_entry_date = _opt_date(arguments, "scr_entry_date")
    scr_notice_date = _opt_date(arguments, "scr_notice_date")
    scr_response_date = _opt_date(arguments, "scr_response_date")
    scr_ceased_date = _opt_date(arguments, "scr_ceased_date")
    scr_notice_type = req_enum(arguments, "scr_notice_type", SCR_NOTICE_TYPES, default="company_scr_register")
    scr_default_days_in = req_int(arguments, "scr_default_days", default=0, min_val=0, max_val=MAX_DAYS)

    # Statutory constants from pinned JSON (every parameter actively wired)
    ord_gt_num = int(res_cfg["ordinary_s563_gt_num"])
    ord_gt_denom = int(res_cfg["ordinary_s563_gt_denom"])
    spec_gte_num = int(res_cfg["special_s564_gte_num"])
    spec_gte_denom = int(res_cfg["special_s564_gte_denom"])
    sr_file_max_days = int(res_cfg["sr_s622_filing_max_days"])
    sr_fine_base = int(res_cfg["sr_s622_level3_fine_cents"])
    sr_fine_daily = int(res_cfg["sr_s622_daily_default_fine_cents"])
    wr_post_notice_max_days = int(res_cfg["written_s559_post_passage_notice_max_days"])

    agm_min_notice = int(notice_cfg["agm_min_notice_days"])
    gm_lim_min_notice = int(notice_cfg["gm_limited_min_notice_days"])
    gm_unl_min_notice = int(notice_cfg["gm_unlimited_min_notice_days"])
    gm_sn_num = int(notice_cfg["gm_short_notice_votes_gte_num"])
    gm_sn_denom = int(notice_cfg["gm_short_notice_votes_gte_denom"])
    sn_company_min = int(notice_cfg["special_notice_s578_company_min_days"])
    sn_members_min = int(notice_cfg["special_notice_s578_members_min_days"])

    scr_ctrl_num = int(scr_cfg["control_gt_num"])
    scr_ctrl_denom = int(scr_cfg["control_gt_denom"])
    scr_entry_max_days = int(scr_cfg["entry_window_max_days"])
    scr_notice_max_days = int(scr_cfg["notice_issuance_max_days"])
    scr_resp_months = int(scr_cfg["notice_response_max_months"])
    scr_retention_months = int(scr_cfg["retention_months_after_ceasing"])
    scr_fine_base = int(scr_cfg["level4_fine_cents"])
    scr_fine_daily = int(scr_cfg["daily_default_fine_cents"])

    warnings: list[str] = []

    regime_applied = "cap622_part12_commenced_2014_03_03"
    required_notice_days: int | None = None
    is_short_notice: bool | None = None
    short_notice_consent_ok: bool | None = None
    notice_ok: bool | None = None
    special_notice_ok: bool | None = None
    total_votes_cast: int | None = None
    votes_for_bps: int | None = None
    resolution_passed: bool | None = None
    written_resolution_lapse_date: dt.date | None = None
    written_resolution_within_period: bool | None = None
    post_passage_notice_deadline: dt.date | None = None
    post_passage_notice_ok: bool | None = None
    sr_filing_deadline: dt.date | None = None
    sr_filing_ok: bool | None = None
    sr_overdue_days: int = 0
    sr_max_fine_cents: int = 0

    scr_regime_active: bool | None = None
    scr_required: bool | None = None
    shares_bps: int | None = None
    voting_rights_bps: int | None = None
    is_significant_controller: bool | None = None
    scr_entry_deadline: dt.date | None = None
    scr_entry_ok: bool | None = None
    scr_notice_deadline: dt.date | None = None
    scr_notice_ok: bool | None = None
    scr_response_deadline: dt.date | None = None
    scr_response_ok: bool | None = None
    scr_earliest_destruction_date: dt.date | None = None
    scr_default_days_eff: int = 0
    scr_max_fine_cents: int = 0
    all_gates_passed = False

    def _eval_meeting_notice() -> tuple[int, bool, bool, bool, bool | None]:
        if meeting_type == "agm":
            stat_min = agm_min_notice
        elif meeting_type == "gm_limited":
            stat_min = gm_lim_min_notice
        else:
            stat_min = gm_unl_min_notice
        req_days = max(stat_min, articles_notice_days)
        short = notice_days_given < req_days
        if not short:
            consent_ok = True
        elif meeting_type == "agm":
            consent_ok = (
                total_members > 0
                and consenting_members == total_members
                and total_voting_rights > 0
                and consenting_voting_rights == total_voting_rights
            )
        else:
            maj_num = total_members > 0 and (ord_gt_denom * consenting_members > ord_gt_num * total_members)
            votes_95 = total_voting_rights > 0 and (gm_sn_denom * consenting_voting_rights >= gm_sn_num * total_voting_rights)
            consent_ok = maj_num and votes_95
        n_ok = (not short) or consent_ok
        sn_ok: bool | None = None
        if requires_special_notice:
            member_notice_ok = sn_with_meeting_notice or (sn_to_members_days >= sn_members_min)
            sn_ok = (sn_to_company_days >= sn_company_min) and member_notice_ok
        return req_days, short, consent_ok, n_ok, sn_ok

    def _eval_sr_filing(anchor: dt.date) -> tuple[dt.date, bool | None, int, int, str | None]:
        deadline = anchor + dt.timedelta(days=sr_file_max_days)
        if sr_filing_date is None:
            return deadline, None, 0, 0, None
        if sr_filing_date < anchor:
            return deadline, False, 0, 0, "sr_filing_date precedes resolution passed_date."
        if sr_filing_date <= deadline:
            return deadline, True, 0, 0, None
        overdue = (sr_filing_date - deadline).days
        return (
            deadline,
            False,
            overdue,
            sr_fine_base + overdue * sr_fine_daily,
            "Cap. 622 s. 622 late special-resolution filing (>15d): Level 3 HK$10,000 + HK$300/day ceiling.",
        )

    if mode == "meeting_notice":
        required_notice_days, is_short_notice, short_notice_consent_ok, notice_ok, special_notice_ok = (
            _eval_meeting_notice()
        )
        if is_short_notice and not short_notice_consent_ok:
            warnings.append(
                "Cap. 622 s. 571(3) short-notice consent not met (100% for AGM; majority in number and >=95% voting rights for GM)."
            )
        if requires_special_notice and special_notice_ok is False:
            warnings.append(
                "Cap. 622 s. 578(1)-(3) special notice requires >=28 days to company and either simultaneous notice (s. 578(2)) or >=14 days notice (s. 578(3))."
            )
        all_gates_passed = bool(notice_ok) and (special_notice_ok is not False)

    elif mode == "ordinary_resolution":
        required_notice_days, is_short_notice, short_notice_consent_ok, notice_ok, special_notice_ok = (
            _eval_meeting_notice()
        )
        total_votes_cast = votes_for + votes_against
        votes_for_bps = (votes_for * 10_000) // total_votes_cast if total_votes_cast > 0 else 0
        resolution_passed = total_votes_cast > 0 and (ord_gt_denom * votes_for > ord_gt_num * total_votes_cast)
        if not resolution_passed:
            warnings.append("Cap. 622 s. 563 ordinary resolution requires strictly >50% of votes cast.")
        if is_short_notice and not short_notice_consent_ok:
            warnings.append("Cap. 622 s. 571(3) short-notice consent not met.")
        if requires_special_notice and special_notice_ok is False:
            warnings.append("Cap. 622 s. 578(1)-(3) special notice requirement not met.")
        all_gates_passed = bool(notice_ok) and (special_notice_ok is not False) and bool(resolution_passed)

    elif mode == "special_resolution":
        required_notice_days, is_short_notice, short_notice_consent_ok, notice_ok, special_notice_ok = (
            _eval_meeting_notice()
        )
        total_votes_cast = votes_for + votes_against
        votes_for_bps = (votes_for * 10_000) // total_votes_cast if total_votes_cast > 0 else 0
        majority_ok = total_votes_cast > 0 and (spec_gte_denom * votes_for >= spec_gte_num * total_votes_cast)
        resolution_passed = majority_ok and sr_notice_specified
        sr_anchor = passed_date if passed_date is not None else gov_date
        sr_filing_deadline, sr_filing_ok, sr_overdue_days, sr_max_fine_cents, sr_warn = _eval_sr_filing(sr_anchor)
        if not sr_notice_specified:
            warnings.append("Cap. 622 s. 564(4) notice must specify intention to propose resolution as a special resolution.")
        if not majority_ok:
            warnings.append("Cap. 622 s. 564 special resolution requires >=75% of votes cast.")
        if sr_warn is not None:
            warnings.append(sr_warn)
        if is_short_notice and not short_notice_consent_ok:
            warnings.append("Cap. 622 s. 571(3) short-notice consent not met.")
        if requires_special_notice and special_notice_ok is False:
            warnings.append("Cap. 622 s. 578(1)-(3) special notice requirement not met.")
        all_gates_passed = (
            bool(notice_ok)
            and (special_notice_ok is not False)
            and bool(resolution_passed)
            and (sr_filing_ok is not False)
        )

    elif mode == "written_resolution":
        if circ_date is None:
            raise ValueError("circulation_date is required for mode='written_resolution'.")
        eff_passed = passed_date if passed_date is not None else gov_date
        # s. 558(1)(b): "within 28 days beginning on the circulation date" -> Day 1 = circulation_date
        written_resolution_lapse_date = circ_date + dt.timedelta(days=articles_wr_days - 1)
        passed_before_circ = eff_passed < circ_date
        written_resolution_within_period = circ_date <= eff_passed <= written_resolution_lapse_date
        unanimous_ok = elig_total > 0 and (elig_agreed == elig_total)
        special_notice_bar_ok = not requires_special_notice
        resolution_passed = unanimous_ok and written_resolution_within_period and special_notice_bar_ok

        post_passage_notice_deadline = eff_passed + dt.timedelta(days=wr_post_notice_max_days)
        post_reversed = False
        if post_notice_date is not None:
            post_reversed = post_notice_date < eff_passed
            post_passage_notice_ok = eff_passed <= post_notice_date <= post_passage_notice_deadline

        sr_warn: str | None = None
        if is_sr_type:
            sr_filing_deadline, sr_filing_ok, sr_overdue_days, sr_max_fine_cents, sr_warn = _eval_sr_filing(eff_passed)

        if requires_special_notice:
            warnings.append("Cap. 622 s. 548(6) bars written resolutions where special notice is required.")
        if not unanimous_ok:
            warnings.append("Cap. 622 s. 556 statutory written resolution requires agreement by all eligible members.")
        if passed_before_circ:
            warnings.append("passed_date precedes circulation_date.")
        elif not written_resolution_within_period:
            warnings.append("Cap. 622 s. 558 written resolution lapsed outside the agreement period (Day 1 = circulation_date).")
        if post_reversed:
            warnings.append("post_passage_notice_date precedes passed_date.")
        elif post_passage_notice_ok is False:
            warnings.append("Cap. 622 s. 559 notice to members and auditor due within 15 days after passing.")
        if sr_warn is not None:
            warnings.append(sr_warn)
        all_gates_passed = (
            bool(resolution_passed)
            and (post_passage_notice_ok is not False)
            and (sr_filing_ok is not False)
        )

    else:
        # mode == "scr_gate"
        scr_regime_active = gov_date >= scr_comm
        regime_applied = "cap622_div2a_scr_commenced_2018_03_01" if scr_regime_active else "pre_scr_commencement_2018_03_01"
        scr_required = bool(scr_regime_active) and (not is_listed)

        shares_bps = (shares_held * 10_000) // total_shares if total_shares > 0 else 0
        voting_rights_bps = (vr_held * 10_000) // total_voting_rights if total_voting_rights > 0 else 0
        shares_gt_25 = total_shares > 0 and (scr_ctrl_denom * shares_held > scr_ctrl_num * total_shares)
        vr_gt_25 = total_voting_rights > 0 and (scr_ctrl_denom * vr_held > scr_ctrl_num * total_voting_rights)
        is_significant_controller = shares_gt_25 or vr_gt_25 or has_board_right or has_sig_influence

        if not scr_regime_active:
            warnings.append("Cap. 622 Part 12 Div. 2A SCR regime commenced on 2018-03-01.")
            all_gates_passed = True
        elif is_listed:
            all_gates_passed = True
        else:
            entry_reversed = False
            notice_reversed = False
            resp_reversed = False
            entry_days_late = 0
            notice_days_late = 0
            resp_days_late = 0
            if scr_trigger_date is not None:
                scr_entry_deadline = scr_trigger_date + dt.timedelta(days=scr_entry_max_days)
                scr_notice_deadline = scr_trigger_date + dt.timedelta(days=scr_notice_max_days)
                if scr_entry_date is not None:
                    entry_reversed = scr_entry_date < scr_trigger_date
                    scr_entry_ok = scr_trigger_date <= scr_entry_date <= scr_entry_deadline
                    if scr_entry_date > scr_entry_deadline:
                        entry_days_late = (scr_entry_date - scr_entry_deadline).days
                if scr_notice_date is not None:
                    notice_reversed = scr_notice_date < scr_trigger_date
                    scr_notice_ok = scr_trigger_date <= scr_notice_date <= scr_notice_deadline
                    if scr_notice_date > scr_notice_deadline:
                        notice_days_late = (scr_notice_date - scr_notice_deadline).days

            if scr_notice_date is not None:
                scr_response_deadline = _add_calendar_months_clamped(scr_notice_date, scr_resp_months)
                if scr_response_date is not None:
                    resp_reversed = scr_response_date < scr_notice_date
                    scr_response_ok = scr_notice_date <= scr_response_date <= scr_response_deadline
                    if scr_response_date > scr_response_deadline:
                        resp_days_late = (scr_response_date - scr_response_deadline).days

            if scr_ceased_date is not None:
                scr_earliest_destruction_date = _add_calendar_months_clamped(scr_ceased_date, scr_retention_months)

            derived_late_days = max(entry_days_late, notice_days_late)
            if scr_notice_type == "addressee_s653za":
                breach = (resp_days_late > 0) or (scr_default_days_in > 0)
                scr_default_days_eff = 0
                scr_max_fine_cents = scr_fine_base if breach else 0
                all_gates_passed = (
                    (not breach)
                    and (not resp_reversed)
                    and (scr_entry_ok is not False)
                    and (scr_notice_ok is not False)
                )
            elif scr_notice_type == "none":
                scr_default_days_eff = 0
                scr_max_fine_cents = 0
                all_gates_passed = (
                    (scr_entry_ok is not False)
                    and (scr_notice_ok is not False)
                    and (scr_response_ok is not False)
                    and (scr_default_days_in == 0)
                )
            else:
                scr_default_days_eff = max(scr_default_days_in, derived_late_days)
                breach = scr_default_days_eff > 0
                scr_max_fine_cents = (scr_fine_base + scr_default_days_eff * scr_fine_daily) if breach else 0
                all_gates_passed = (
                    (scr_entry_ok is not False)
                    and (scr_notice_ok is not False)
                    and (scr_response_ok is not False)
                    and (scr_default_days_eff == 0)
                )

            if entry_reversed:
                warnings.append("scr_entry_date precedes scr_trigger_date.")
            elif entry_days_late > 0:
                warnings.append("Cap. 622 ss. 653J/653K SCR entry exceeds 7-day window.")
            if notice_reversed:
                warnings.append("scr_notice_date precedes scr_trigger_date.")
            elif notice_days_late > 0:
                warnings.append("Cap. 622 ss. 653P/653T SCR notice issuance exceeds 7-day window.")
            if resp_reversed:
                warnings.append("scr_response_date precedes scr_notice_date.")
            elif resp_days_late > 0:
                warnings.append("Cap. 622 ss. 653Q/653R/653U SCR notice response exceeds 1-month window (s. 653ZA Level 4).")
            if resp_days_late > 0 and scr_notice_type == "company_scr_register":
                warnings.append("Addressee response overdue (>1 month): separate s. 653ZA Level 4 fine applies to addressee.")

    res: dict[str, Any] = {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "regime_applied": regime_applied,
        "mode": mode,
        "governing_date": gov_date.isoformat(),
        "meeting_type": meeting_type,
        "required_notice_days": required_notice_days,
        "is_short_notice": is_short_notice,
        "short_notice_consent_ok": short_notice_consent_ok,
        "notice_ok": notice_ok,
        "special_notice_ok": special_notice_ok,
        "total_votes_cast": total_votes_cast,
        "votes_for_bps": votes_for_bps,
        "resolution_passed": resolution_passed,
        "written_resolution_lapse_date": _iso_or_none(written_resolution_lapse_date),
        "written_resolution_within_period": written_resolution_within_period,
        "post_passage_notice_deadline": _iso_or_none(post_passage_notice_deadline),
        "post_passage_notice_ok": post_passage_notice_ok,
        "sr_filing_deadline": _iso_or_none(sr_filing_deadline),
        "sr_filing_ok": sr_filing_ok,
        "sr_overdue_days": sr_overdue_days,
        "sr_max_fine_cents": sr_max_fine_cents,
        "scr_regime_active": scr_regime_active,
        "scr_required": scr_required,
        "shares_bps": shares_bps,
        "voting_rights_bps": voting_rights_bps,
        "is_significant_controller": is_significant_controller,
        "scr_entry_deadline": _iso_or_none(scr_entry_deadline),
        "scr_entry_ok": scr_entry_ok,
        "scr_notice_deadline": _iso_or_none(scr_notice_deadline),
        "scr_notice_ok": scr_notice_ok,
        "scr_response_deadline": _iso_or_none(scr_response_deadline),
        "scr_response_ok": scr_response_ok,
        "scr_earliest_destruction_date": _iso_or_none(scr_earliest_destruction_date),
        "scr_default_days": scr_default_days_eff,
        "scr_max_fine_cents": scr_max_fine_cents,
        "all_gates_passed": all_gates_passed,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }
    if warnings:
        res["stale_weight_warning"] = " | ".join(warnings)
    return res


HANDLERS = {"hk_cap622_resolutions_scr_eval": handle_hk_cap622_resolutions_scr_eval}
