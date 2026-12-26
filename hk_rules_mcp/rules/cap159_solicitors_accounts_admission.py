"""Cap. 159 Legal Practitioners accounts report, admission/practice, and CPD gates."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "statutes"
TOOL = "hk_cap159_solicitors_gates_eval"
FACT_FILE = "facts/cap159_solicitors_accounts_admission.json"
STATUTORY_CUTOFFS = {
    "cap159_baseline_law_from": "1997-07-01",
    "cap159_s6_6b_pmc_effective": "2023-07-03",
}

FIRST_DATE = "1997-07-01"
LAST_DATE = "2099-12-31"
TIER1 = "tier1_official_vectors"
TIER3 = "tier3_lean4_proved"

MODES = ("accountants_report", "admission_and_practice", "cpd")
ADMISSION_STAGES = ("trainee_contract", "unconditional_pc", "supervise_office", "trainee_principal")
CPD_ROLES = ("solicitor", "trainee_solicitor")

ACCOUNTANTS_REPORT_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact",
    "HKRules.Rules.Professions.SolicitorsGates.cap159a_delivery_deadline_monotone",
    "HKRules.Rules.Professions.SolicitorsGates.cap159a_delivered_on_time_iff",
    "HKRules.Rules.Professions.SolicitorsGates.cap159a_days_overdue_eq_zero_iff",
    "HKRules.Rules.Professions.SolicitorsGates.cap159a_period_meets_12_months_iff",
    "HKRules.Rules.Professions.SolicitorsGates.cap159a_period_duration_exception_holds",
    "HKRules.Rules.Professions.SolicitorsGates.cap159f_record_retention_eq_72_months",
)
ADMISSION_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact",
    "HKRules.Rules.Professions.SolicitorsGates.cap159j_reduction_capped_at_6_months",
    "HKRules.Rules.Professions.SolicitorsGates.cap159j_required_contract_months_bounds",
    "HKRules.Rules.Professions.SolicitorsGates.cap159j_secondment_limit_iff",
    "HKRules.Rules.Professions.SolicitorsGates.cap159j_excess_leave_steps_down_and_blocks_compliance",
    "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6_unconditional_pc_requires_pmc",
    "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6_gap_over_30_blocks_without_full_waiver",
    "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6b_pmc_cutoff_routing",
    "HKRules.Rules.Professions.SolicitorsGates.cap159_s6_6_waiver_reduces_threshold_monotone",
    "HKRules.Rules.Professions.SolicitorsGates.cap159h_r4a_office_supervision_iff",
    "HKRules.Rules.Professions.SolicitorsGates.cap159_s20_principal_5yr_or_leave_iff",
)
CPD_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Professions.SolicitorsGates.cap159_statutory_constants_exact",
    "HKRules.Rules.Professions.SolicitorsGates.cap159w_cpd_full_year_and_pro_rata_monotone",
    "HKRules.Rules.Professions.SolicitorsGates.cap159w_cpd_tier_stepdown_honesty",
)

_DAY = {"type": "string", "format": "date"}
_FIELDS: dict[str, dict[str, Any]] = {
    "accountants_report": {
        "accounting_period_start": {
            **_DAY,
            "description": "Start date of the accounting period covered by the Accountant's Report (Cap. 159A r. 8).",
        },
        "accounting_period_end": {
            **_DAY,
            "description": "End date of the accounting period covered by the Accountant's Report.",
        },
        "delivery_date": {
            **_DAY,
            "description": "Date the Accountant's Report is delivered to the Law Society Council.",
        },
        "ceased_practice": {
            "type": "boolean",
            "description": "True if the firm ceased practice and is delivering its final report (s. 8 / Cap. 159A).",
        },
        "cessation_date": {
            **_DAY,
            "description": "Required when ceased_practice is true: date the firm ceased practice.",
        },
        "last_book_entry_date": {
            **_DAY,
            "description": "Optional date of the last entry in client account records (Cap. 159F r. 10(6) 6-year retention).",
        },
        "council_shorter_deadline_months": {
            "type": "integer",
            "minimum": 1,
            "maximum": 6,
            "description": "Optional shorter delivery window directed by Council (1 to 6 months; defaults to 6).",
        },
        "is_first_report_or_changed_period": {
            "type": "boolean",
            "description": "True when a shorter-than-12-month period is allowed for an initial or changed accounting period.",
        },
    },
    "admission_and_practice": {
        "stage": {
            "type": "string",
            "enum": list(ADMISSION_STAGES),
            "description": (
                "trainee_contract: Cap. 159J 2-year contract, r. 9A max 6-month discretionary reduction, "
                "r. 9(3) max 12-month secondment. "
                "unconditional_pc: Cap. 159 s. 6(6)/6(6A)/6(6B) 2-year post-admission HK employment + PMC from 2023-07-03. "
                "supervise_office: Cap. 159H r. 4A(b) office supervision. "
                "trainee_principal: Cap. 159 s. 20(1) 5-year continuous HK practice."
            ),
        },
        "prior_relevant_years": {"type": "integer", "minimum": 0, "maximum": 50},
        "prior_experience_within_10_years": {"type": "boolean"},
        "completed_contract_months": {"type": "integer", "minimum": 0, "maximum": 120},
        "secondment_months": {"type": "integer", "minimum": 0, "maximum": 120},
        "approved_reduction_months": {"type": "integer", "minimum": 0, "maximum": 6},
        "excess_leave_working_days": {"type": "integer", "minimum": 0, "maximum": 500},
        "application_date": {
            **_DAY,
            "description": (
                "Optional date of first unconditional practising certificate application "
                "(routes s. 6(6B) PMC requirement effective 2023-07-03; defaults to post-2023-07-03)."
            ),
        },
        "post_admission_hk_employment_months": {"type": "integer", "minimum": 0, "maximum": 600},
        "qualifying_gap_over_30_days": {"type": "boolean"},
        "practice_management_course_done": {"type": "boolean"},
        "substantial_experience_waiver_months": {"type": "integer", "minimum": 0, "maximum": 24},
        "total_legal_experience_years": {"type": "integer", "minimum": 0, "maximum": 60},
        "holds_unconditional_pc": {"type": "boolean"},
        "months_since_admission": {"type": "integer", "minimum": 0, "maximum": 600},
        "is_principal_or_employed_solicitor": {"type": "boolean"},
        "in_normal_attendance_open_days": {"type": "boolean"},
        "continuous_hk_practice_months": {"type": "integer", "minimum": 0, "maximum": 600},
        "has_society_special_leave": {"type": "boolean"},
    },
    "cpd": {
        "practitioner_role": {
            "type": "string",
            "enum": list(CPD_ROLES),
            "description": "Whether the practitioner is an admitted solicitor or a trainee solicitor (Cap. 159W r. 5).",
        },
        "practice_year_months_active": {
            "type": "integer",
            "minimum": 1,
            "maximum": 12,
            "description": "Months active during the 1 Nov - 31 Oct CPD practice year (1 to 12; defaults to 12).",
        },
        "cpd_points_earned": {
            "type": "integer",
            "minimum": 0,
            "maximum": 500,
            "description": "Whole CPD accreditation points accumulated in the CPD practice year.",
        },
        "cpd_practice_year_start_year": {
            "type": "integer",
            "minimum": 1998,
            "maximum": 2099,
            "description": "Optional start year of the 1 Nov - 31 Oct CPD practice year.",
        },
    },
}

_REQUIRED: dict[str, list[str]] = {
    "accountants_report": ["accounting_period_start", "accounting_period_end", "delivery_date"],
    "admission_and_practice": ["stage"],
    "cpd": ["practitioner_role", "cpd_points_earned"],
}

_STAGE_FIELDS: dict[str, frozenset[str]] = {
    "trainee_contract": frozenset({
        "prior_relevant_years",
        "prior_experience_within_10_years",
        "completed_contract_months",
        "secondment_months",
        "approved_reduction_months",
        "excess_leave_working_days",
    }),
    "unconditional_pc": frozenset({
        "application_date",
        "post_admission_hk_employment_months",
        "qualifying_gap_over_30_days",
        "practice_management_course_done",
        "substantial_experience_waiver_months",
        "total_legal_experience_years",
    }),
    "supervise_office": frozenset({
        "holds_unconditional_pc",
        "months_since_admission",
        "is_principal_or_employed_solicitor",
        "in_normal_attendance_open_days",
    }),
    "trainee_principal": frozenset({
        "continuous_hk_practice_months",
        "has_society_special_leave",
    }),
}

TOOLS: list[dict[str, Any]] = [{
    "name": TOOL,
    "description": (
        "Hong Kong Legal Practitioners Ordinance (Cap. 159) deterministic gates: "
        "accountants_report (Cap. 159A 6-month delivery deadline, >=12-month period, Cap. 159F 6-year record retention), "
        "admission_and_practice (Cap. 159J 2-year trainee contract with max 6-month discretionary r. 9A reduction "
        "and 12-month r. 9(3) secondment, s. 6(6)/6(6A)/6(6B) unconditional PC with 2023-07-03 PMC cutoff, "
        "Cap. 159H r. 4A office supervision, s. 20(1) 5-year trainee principal gate), "
        "and cpd (Cap. 159W 15 annual CPD points for the 1 Nov - 31 Oct practice year)."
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
}]


def _date(raw: Any, field: str) -> date:
    day = req_iso_date(raw, field)
    if not isinstance(raw, str) or day.isoformat() != raw or not (FIRST_DATE <= raw <= LAST_DATE):
        raise ValueError(f"{field} must use canonical YYYY-MM-DD and be from {FIRST_DATE} to {LAST_DATE}.")
    return day


def _add_months(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def _eval_accountants_report(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    rules = facts["accountants_report"]
    period_start = _date(args["accounting_period_start"], "accounting_period_start")
    period_end = _date(args["accounting_period_end"], "accounting_period_end")
    delivery_date = _date(args["delivery_date"], "delivery_date")
    if period_end < period_start:
        raise ValueError("accounting_period_end cannot precede accounting_period_start.")
    if delivery_date < period_end:
        raise ValueError("delivery_date cannot precede accounting_period_end.")

    ceased = req_bool(args, "ceased_practice", default=False)
    cessation: date | None = None
    if ceased:
        if "cessation_date" not in args:
            raise ValueError("cessation_date is required when ceased_practice is true.")
        cessation = _date(args["cessation_date"], "cessation_date")
        if cessation < period_start:
            raise ValueError("cessation_date cannot precede accounting_period_start.")
        if delivery_date < cessation:
            raise ValueError("delivery_date cannot precede cessation_date.")
    elif "cessation_date" in args:
        raise ValueError("cessation_date applies only when ceased_practice is true.")

    last_entry: date | None = None
    if "last_book_entry_date" in args:
        last_entry = _date(args["last_book_entry_date"], "last_book_entry_date")

    deadline_months = req_int(
        args,
        "council_shorter_deadline_months",
        default=rules["max_delivery_deadline_months"],
        min_val=1,
        max_val=rules["max_delivery_deadline_months"],
    )
    first_or_changed = req_bool(args, "is_first_report_or_changed_period", default=False)

    basis_date = cessation if ceased and cessation is not None else period_end
    deadline = _add_months(basis_date, deadline_months)
    delivered_on_time = delivery_date <= deadline
    days_overdue = max(0, (delivery_date - deadline).days)

    min_end_next = _add_months(period_start, rules["min_accounting_period_months"])
    period_meets_12_months = (period_end + timedelta(days=1)) >= min_end_next
    period_duration_compliant = period_meets_12_months or ceased or first_or_changed

    retention_years = int(rules["record_retention_years"])
    retention_until = _add_months(last_entry, int(rules["record_retention_months"])).isoformat() if last_entry else None

    return {
        "rule_id": "cap159.accountants_report",
        "regime_applied": "cap159a_accountants_report_and_cap159f_retention",
        "accounting_period_start": period_start.isoformat(),
        "accounting_period_end": period_end.isoformat(),
        "delivery_date": delivery_date.isoformat(),
        "ceased_practice": ceased,
        "cessation_date": cessation.isoformat() if cessation else None,
        "delivery_deadline_basis_date": basis_date.isoformat(),
        "delivery_window_months": deadline_months,
        "report_delivery_deadline": deadline.isoformat(),
        "delivered_on_time": delivered_on_time,
        "days_overdue": days_overdue,
        "period_meets_12_month_minimum": period_meets_12_months,
        "is_first_report_or_changed_period": first_or_changed,
        "period_duration_compliant": period_duration_compliant,
        "record_retention_years": retention_years,
        "record_retention_until": retention_until,
        "records_kept_in_hk_required": bool(rules["records_kept_in_hk_required"]),
        "compliant": delivered_on_time and period_duration_compliant,
        "verification_tier": TIER3,
        "lean_theorems": list(ACCOUNTANTS_REPORT_LEAN_THEOREMS),
        "scope_note": (
            "Cap. 159A r. 8 requires accounting periods >= 12 months (unless initial/changed period or cessation) "
            "and delivery <= 6 months after period end or cessation. Cap. 159F r. 10(6)-(6A) mandates 6-year retention in HK."
        ),
    }


def _eval_admission_and_practice(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    rules = facts["admission_and_practice"]
    stage = req_enum(args, "stage", ADMISSION_STAGES)
    extra = args.keys() - {"mode", "stage", *_STAGE_FIELDS[stage]}
    if extra:
        raise ValueError(f"Unknown or inapplicable fields for stage {stage}: {', '.join(sorted(extra))}.")

    base: dict[str, Any] = {
        "rule_id": "cap159.admission_and_practice",
        "regime_applied": f"cap159_{stage}",
        "stage": stage,
        "verification_tier": TIER3,
        "lean_theorems": list(ADMISSION_LEAN_THEOREMS),
    }

    if stage == "trainee_contract":
        std_months = int(rules["trainee_contract_months"])
        max_red = int(rules["trainee_max_reduction_months"])
        min_prior = int(rules["trainee_reduction_min_prior_years"])
        prior_window_years = int(rules["trainee_prior_experience_window_years"])
        max_sec = int(rules["trainee_max_secondment_months"])
        leave_allowance = int(rules["trainee_leave_allowance_working_days"])

        prior_years = req_int(args, "prior_relevant_years", default=0, min_val=0, max_val=50)
        within_window = req_bool(args, "prior_experience_within_10_years", default=True)
        completed = req_int(args, "completed_contract_months", default=0, min_val=0, max_val=120)
        secondment = req_int(args, "secondment_months", default=0, min_val=0, max_val=120)
        excess_leave = req_int(args, "excess_leave_working_days", default=0, min_val=0, max_val=500)

        eligible_reduction = min(max_red, prior_years - (min_prior - 1)) if (within_window and prior_years >= min_prior) else 0
        applied_reduction = req_int(args, "approved_reduction_months", default=0, min_val=0, max_val=max_red)
        reduction_exceeds_formula = applied_reduction > eligible_reduction

        required_months = std_months - applied_reduction
        secondment_ok = secondment <= max_sec
        excess_leave_ext_required = excess_leave > 0
        contract_complete = (completed >= required_months) and secondment_ok and (not excess_leave_ext_required)
        step_down = excess_leave_ext_required or reduction_exceeds_formula

        scope_note = (
            f"Cap. 159J specifies a {std_months}-month trainee solicitor contract. "
            f"Rule 9A(3) allows a discretionary prior-experience reduction up to {max_red} months "
            f"(within {prior_window_years} years, min {min_prior} years) only upon Law Society approval "
            "(defaults to 0 unless approved_reduction_months is supplied); "
            f"rule 9(3) caps secondment at {max_sec} months without shortening total term."
        )
        if excess_leave_ext_required:
            scope_note += (
                f" Leave above {leave_allowance} working days requires extending the contract period; "
                "working-days-to-calendar-months conversion is not formalized in Lean, so this receipt steps down to tier1_official_vectors."
            )
        if reduction_exceeds_formula:
            scope_note += (
                " approved_reduction_months exceeds the guideline r. 9A(3) formula for the supplied prior_relevant_years; "
                "verify written Law Society approval (stepped down to tier1_official_vectors)."
            )

        return {
            **base,
            "standard_contract_months": std_months,
            "max_reduction_months": max_red,
            "prior_experience_window_years": prior_window_years,
            "prior_relevant_years": prior_years,
            "prior_experience_within_10_years": within_window,
            "eligible_reduction_months": eligible_reduction,
            "applied_reduction_months": applied_reduction,
            "reduction_exceeds_guideline_formula": reduction_exceeds_formula,
            "required_contract_months": required_months,
            "completed_contract_months": completed,
            "secondment_months": secondment,
            "max_secondment_months": max_sec,
            "secondment_within_limit": secondment_ok,
            "excess_leave_extension_working_days": excess_leave,
            "excess_leave_extension_required": excess_leave_ext_required,
            "leave_allowance_working_days": leave_allowance,
            "compliant": contract_complete,
            "verification_tier": TIER1 if step_down else TIER3,
            "lean_theorems": [] if step_down else list(ADMISSION_LEAN_THEOREMS),
            "scope_note": scope_note,
        }

    if stage == "unconditional_pc":
        std_months = int(rules["s6_6_post_admission_employment_months"])
        max_gap_days = int(rules["s6_6_max_continuity_gap_days"])
        guideline_exp_years = int(rules["s6_6a_guideline_substantial_exp_years"])
        pmc_cutoff = str(rules["s6_6b_pmc_effective_date"])

        app_date: date | None = None
        if "application_date" in args:
            app_date = _date(args["application_date"], "application_date")
        pmc_required = True if app_date is None else (app_date.isoformat() >= pmc_cutoff)

        employed = req_int(args, "post_admission_hk_employment_months", default=0, min_val=0, max_val=600)
        gap_over_30 = req_bool(args, "qualifying_gap_over_30_days", default=False)
        pmc_done = req_bool(args, "practice_management_course_done", default=False)
        waiver = req_int(args, "substantial_experience_waiver_months", default=0, min_val=0, max_val=std_months)
        total_exp_years = req_int(args, "total_legal_experience_years", default=0, min_val=0, max_val=60)

        effective_required = std_months - waiver
        continuity_ok = (not gap_over_30) or (waiver == std_months)
        employment_satisfied = (employed >= effective_required) and continuity_ok
        qualifies_guideline = total_exp_years > guideline_exp_years
        eligible = employment_satisfied and ((not pmc_required) or pmc_done)
        effective_regime = "post_2023_07_03_pmc_required" if pmc_required else "pre_2023_07_03_no_pmc"

        return {
            **base,
            "application_date": app_date.isoformat() if app_date else None,
            "pmc_effective_date": pmc_cutoff,
            "pmc_required": pmc_required,
            "effective_regime": effective_regime,
            "standard_required_months": std_months,
            "max_continuity_gap_days": max_gap_days,
            "substantial_experience_waiver_months": waiver,
            "effective_required_months": effective_required,
            "post_admission_hk_employment_months": employed,
            "qualifying_gap_over_30_days": gap_over_30,
            "employment_satisfied": employment_satisfied,
            "practice_management_course_done": pmc_done,
            "total_legal_experience_years": total_exp_years,
            "qualifies_substantial_exp_guideline": qualifies_guideline,
            "unconditional_pc_eligible": eligible,
            "may_practise_as_sole_proprietor_or_partner": eligible,
            "compliant": eligible,
            "scope_note": (
                f"Cap. 159 s. 6(6) requires {std_months} months continuous HK post-admission employment "
                f"(s. 6(6B) mandatory practice management course applies to first unconditional PC applications "
                f"on/after {pmc_cutoff}; omitted application_date defaults to the post-{pmc_cutoff} regime). "
                f"The {max_gap_days}-day continuity gap rule and >{guideline_exp_years}-year substantial experience "
                "threshold are Law Society Consents Committee guidelines, not statutory text of Cap. 159."
            ),
        }

    if stage == "supervise_office":
        min_months = int(rules["spr_r4a_min_admission_months"])
        uncond_pc = req_bool(args, "holds_unconditional_pc", default=False)
        months_admitted = req_int(args, "months_since_admission", default=0, min_val=0, max_val=600)
        principal_or_emp = req_bool(args, "is_principal_or_employed_solicitor", default=False)
        attendance = req_bool(args, "in_normal_attendance_open_days", default=False)
        eligible = uncond_pc and (months_admitted >= min_months) and principal_or_emp and attendance

        return {
            **base,
            "min_months_since_admission": min_months,
            "holds_unconditional_pc": uncond_pc,
            "months_since_admission": months_admitted,
            "is_principal_or_employed_solicitor": principal_or_emp,
            "in_normal_attendance_open_days": attendance,
            "eligible_to_supervise_office": eligible,
            "compliant": eligible,
            "scope_note": (
                "Cap. 159H r. 4A(b) requires every office open to the public to be attended each open day by a "
                f"principal or employed solicitor admitted >= {min_months} months holding an unconditional practising certificate."
            ),
        }

    # trainee_principal
    min_months = int(rules["s20_principal_min_continuous_hk_practice_months"])
    continuous = req_int(args, "continuous_hk_practice_months", default=0, min_val=0, max_val=600)
    special_leave = req_bool(args, "has_society_special_leave", default=False)
    requires_leave = continuous < min_months
    eligible = (not requires_leave) or special_leave

    return {
        **base,
        "min_continuous_practice_months": min_months,
        "continuous_hk_practice_months": continuous,
        "has_society_special_leave": special_leave,
        "requires_special_leave": requires_leave,
        "eligible_as_trainee_principal": eligible,
        "compliant": eligible,
        "scope_note": (
            f"Cap. 159 s. 20(1) prohibits employing a trainee solicitor or acting as principal without "
            f"{min_months} months continuous HK practice unless the Society grants special leave in writing."
        ),
    }


def _eval_cpd(args: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    rules = facts["cpd"]
    role = req_enum(args, "practitioner_role", CPD_ROLES)
    months_active = req_int(args, "practice_year_months_active", default=12, min_val=1, max_val=12)
    earned = req_int(args, "cpd_points_earned", min_val=0, max_val=500)
    start_year: int | None = None
    if "cpd_practice_year_start_year" in args:
        start_year = req_int(args, "cpd_practice_year_start_year", min_val=1998, max_val=2099)

    sm = int(rules["practice_year_start_month"])
    sd = int(rules["practice_year_start_day"])
    em = int(rules["practice_year_end_month"])
    ed = int(rules["practice_year_end_day"])
    annual_points = int(rules["annual_points_required"])
    pro_rata = months_active < 12
    required_points = (annual_points * months_active + 11) // 12 if pro_rata else annual_points
    shortfall = max(0, required_points - earned)
    compliant = earned >= required_points

    year_start = f"{start_year}-{sm:02d}-{sd:02d}" if start_year is not None else None
    year_end = f"{start_year + 1}-{em:02d}-{ed:02d}" if start_year is not None else None

    return {
        "rule_id": "cap159.cpd",
        "regime_applied": "cap159w_cpd_full_year" if not pro_rata else "cap159w_cpd_pro_rata_ceiling",
        "practitioner_role": role,
        "practice_year_months_active": months_active,
        "cpd_practice_year_start": year_start,
        "cpd_practice_year_end": year_end,
        "annual_statutory_points": annual_points,
        "pro_rata_applied": pro_rata,
        "required_cpd_points": required_points,
        "cpd_points_earned": earned,
        "points_shortfall": shortfall,
        "trainee_two_year_points_required": int(rules["trainee_two_year_points_required"]) if role == "trainee_solicitor" else None,
        "compliant": compliant,
        "verification_tier": TIER1 if pro_rata else TIER3,
        "lean_theorems": [] if pro_rata else list(CPD_LEAN_THEOREMS),
        "scope_note": (
            f"Cap. 159W r. 5 requires {annual_points} CPD points per {sd} Nov - {ed} Oct practice year "
            f"({rules['trainee_two_year_points_required']} points across a 2-year trainee contract). "
            "Cap. 159W phased in for solicitors on 1998-01-01, 1999-01-01, 2000-01-01, and 2003-01-01. "
            "Part-year calls use an integer ceiling pro-rata estimate and step down to tier1_official_vectors; verify exact "
            "month-band reductions against the Law Society CPD Information Package tables."
        ),
    }


def handle_hk_cap159_solicitors_gates_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be an object.")
    mode = req_enum(arguments, "mode", MODES)
    extra = arguments.keys() - {"mode", *_FIELDS[mode]}
    if extra:
        raise ValueError(f"Unknown or inapplicable fields for {mode}: {', '.join(sorted(extra))}.")
    if any(value is None for value in arguments.values()):
        raise ValueError("Omit optional fields instead of passing null.")
    missing = [key for key in _REQUIRED[mode] if key not in arguments]
    if missing:
        raise ValueError(f"Missing for {mode}: {', '.join(missing)}.")

    facts = load_fact_json(FACT_FILE)
    if mode == "accountants_report":
        res = _eval_accountants_report(arguments, facts)
    elif mode == "admission_and_practice":
        res = _eval_admission_and_practice(arguments, facts)
    else:
        res = _eval_cpd(arguments, facts)

    return {
        "ok": True,
        "mode": mode,
        **res,
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS = {TOOL: handle_hk_cap159_solicitors_gates_eval}
