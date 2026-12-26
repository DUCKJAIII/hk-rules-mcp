"""Cap. 637 Limited Partnership Fund & Cap. 571 Part IVA Open-ended Fund Company Gates plugin."""

from __future__ import annotations

import datetime as dt
from typing import Any

from hk_rules_mcp.rules import (
    fact_pin_for,
    load_fact_json,
    req_bool,
    req_enum,
    req_int,
    req_iso_date,
)

PACK = "funds"
FACT_FILE = "facts/cap637_lpf_ofc_gates.json"
RULE_ID = "funds.cap637_lpf_and_cap571_ofc"
VERIFICATION_TIER = "tier3_lean4_proved"
STATUTORY_CUTOFFS = {
    "cap637_lpf_commencement": "2020-08-31",
    "cap571_ofc_commencement": "2018-07-30",
    "fund_redomiciliation_commencement": "2021-11-01",
}

VEHICLE_TYPES = ("lpf", "ofc")
LEAN_THEOREMS = [
    "HKRules.Rules.Funds.LpfOfcGates.lpf_no_separate_legal_personality_and_ofc_has_personality",
    "HKRules.Rules.Funds.LpfOfcGates.lpf_requires_gp_and_lp_at_least_two_partners",
    "HKRules.Rules.Funds.LpfOfcGates.lpf_all_core_roles_and_6yr_retention_required",
    "HKRules.Rules.Funds.LpfOfcGates.lpf_filing_deadlines_exact_15_42_15",
    "HKRules.Rules.Funds.LpfOfcGates.ofc_requires_two_individual_one_independent_no_corporate",
    "HKRules.Rules.Funds.LpfOfcGates.ofc_requires_type9_and_independent_qualified_custodian",
    "HKRules.Rules.Funds.LpfOfcGates.ofc_report_deadlines_exact_4m_and_2m",
    "HKRules.Rules.Funds.LpfOfcGates.redomiciliation_requires_2021_11_01_and_60d_dereg",
    "HKRules.Rules.Funds.LpfOfcGates.all_gates_passed_iff_empty_deficiencies",
    "HKRules.Rules.Funds.LpfOfcGates.lpf_role_and_retention_monotonicity",
]

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap637_lpf_ofc_eval",
        "description": (
            "Deterministic Hong Kong Cap. 637 Limited Partnership Fund (LPF, commenced 2020-08-31) "
            "and Cap. 571 Part IVA / Cap. 571AQ Open-ended Fund Company (OFC, commenced 2018-07-30; "
            "inward re-domiciliation 2021-11-01 under Cap. 637 s.82E and Cap. 571 s.112ZJB/s.112ZJE) evaluator. "
            "Checks LPF >=2 partners (1 GP + 1 LP, s.7), no separate legal personality (s.15), HK "
            "registered office (s.18), investment manager (s.20), AML responsible person (s.33), HK "
            "auditor (s.21), 6-year post-dissolution retention of s.29(1) records under s.72 (advisory "
            "only: Cap. 112 s.51C 7y tax & Cap. 615 5y AML), 15d LPF4A (ss.25/31) / LPF4B (ss.23(6)/25) change notice, "
            "42d LPF5 annual return (s.24), and 15d LPF8 dissolution notice (ss.70-71; 15d notice under "
            "s.70(6)). Checks OFC separate legal personality / SFC one-stop incorporation (s.112C), >=2 "
            "individual directors (s.112U; min age 18 s.112W; corporate director prohibited s.112V), SFC "
            "Type 9 manager (s.112Z), qualified custodian (s.112ZA), plus non-statutory SFC OFC Code "
            "gates (independent director, independent custodian, 4m annual report, 2m interim report "
            "optional for private OFCs). Checks 2021-11-01 re-domiciliation cutoff and required 60d "
            "foreign deregistration clock."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "vehicle_type": {
                    "type": "string",
                    "enum": list(VEHICLE_TYPES),
                    "description": "Hong Kong fund vehicle regime: 'lpf' (Cap. 637) or 'ofc' (Cap. 571 Pt. IVA).",
                },
                "assessment_date": {
                    "type": "string",
                    "description": "Exact YYYY-MM-DD date with no whitespace (>= 2020-08-31 for LPF, >= 2018-07-30 for OFC).",
                },
                "is_redomiciliation": {
                    "type": "boolean",
                    "description": "True if inward re-domiciliation of a non-HK fund (effective 2021-11-01; requires foreign_deregistration_days_after_reg).",
                },
                "foreign_deregistration_days_after_reg": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Calendar days from HK registration to foreign deregistration (required and <= 60 when is_redomiciliation=True).",
                },
                "general_partner_count": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of LPF general partners (>= 1 required; default 0).",
                },
                "limited_partner_count": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of LPF limited partners (>= 1 required; default 0).",
                },
                "has_hk_registered_office": {
                    "type": "boolean",
                    "description": "LPF maintains a Hong Kong registered office under Cap. 637 s.18 (default False).",
                },
                "has_investment_manager": {
                    "type": "boolean",
                    "description": "LPF has appointed an eligible investment manager under Cap. 637 s.20 (default False).",
                },
                "has_aml_responsible_person": {
                    "type": "boolean",
                    "description": "LPF has appointed an AML/CFT responsible person under Cap. 637 s.33 (default False).",
                },
                "has_hk_auditor": {
                    "type": "boolean",
                    "description": "LPF has appointed an independent HK practising CPA auditor under Cap. 637 s.21 (default False).",
                },
                "record_retention_years": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "LPF post-dissolution record-retention period in years (>= 6 required under Cap. 637 s.72; default 0).",
                },
                "change_notice_days": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "LPF Form LPF4A/LPF4B change notification lag in calendar days (<= 15 required when supplied).",
                },
                "annual_return_days": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "LPF Form LPF5 annual return filing lag after anniversary in calendar days (<= 42 when supplied).",
                },
                "dissolution_notice_days": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "LPF Form LPF8 dissolution notice lag in calendar days (<= 15 under s.70(6) when supplied).",
                },
                "individual_director_count": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "OFC natural-person director count (>= 2 required under s.112U; default 0).",
                },
                "independent_director_count": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "OFC director independent of the custodian under SFC OFC Code (>= 1 and <= individual_director_count; default 0).",
                },
                "has_corporate_director": {
                    "type": "boolean",
                    "description": "True if OFC has a body corporate director (prohibited under Cap. 571 s.112V; default False).",
                },
                "has_sfc_type9_manager": {
                    "type": "boolean",
                    "description": "OFC has appointed an SFC Type 9 licensed/registered investment manager under s.112Z (default False).",
                },
                "has_qualified_custodian": {
                    "type": "boolean",
                    "description": "OFC scheme property is entrusted to an eligible custodian under s.112ZA (default False).",
                },
                "custodian_independent_from_manager": {
                    "type": "boolean",
                    "description": "OFC custodian is functionally independent from the investment manager under SFC OFC Code (default False).",
                },
                "is_public_ofc": {
                    "type": "boolean",
                    "description": "True if OFC is SFC-authorized for public offering (interim report optional for private OFCs; default False).",
                },
                "annual_report_months": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Months after financial year end to publish audited OFC annual report under SFC OFC Code (<= 4 when supplied).",
                },
                "interim_report_months": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Months after half-year end to publish OFC interim report under SFC OFC Code (<= 2 when supplied; optional for private OFCs).",
                },
            },
            "required": ["vehicle_type", "assessment_date"],
        },
    }
]


def _req_opt_int(arguments: dict[str, Any], key: str, *, min_val: int = 0) -> int | None:
    if key not in arguments or arguments[key] is None:
        return None
    return req_int(arguments, key, min_val=min_val)


def eval_cap637_lpf_ofc(
    *,
    vehicle_type: str,
    assessment_date: dt.date,
    is_redomiciliation: bool = False,
    foreign_deregistration_days_after_reg: int | None = None,
    general_partner_count: int = 0,
    limited_partner_count: int = 0,
    has_hk_registered_office: bool = False,
    has_investment_manager: bool = False,
    has_aml_responsible_person: bool = False,
    has_hk_auditor: bool = False,
    record_retention_years: int = 0,
    change_notice_days: int | None = None,
    annual_return_days: int | None = None,
    dissolution_notice_days: int | None = None,
    individual_director_count: int = 0,
    independent_director_count: int = 0,
    has_corporate_director: bool = False,
    has_sfc_type9_manager: bool = False,
    has_qualified_custodian: bool = False,
    custodian_independent_from_manager: bool = False,
    is_public_ofc: bool = False,
    annual_report_months: int | None = None,
    interim_report_months: int | None = None,
) -> dict[str, Any]:
    if vehicle_type not in VEHICLE_TYPES:
        raise ValueError(f"Unsupported vehicle_type: {vehicle_type!r}")

    facts = load_fact_json(FACT_FILE)
    lpf_commencement = dt.date.fromisoformat(str(facts["lpf_commencement_date"]))
    ofc_commencement = dt.date.fromisoformat(str(facts["ofc_commencement_date"]))
    redom_commencement = dt.date.fromisoformat(str(facts["redomiciliation_commencement_date"]))

    if vehicle_type == "lpf" and assessment_date < lpf_commencement:
        raise ValueError(
            f"assessment_date must be >= {lpf_commencement.isoformat()} (Cap. 637 LPF commencement)."
        )
    if vehicle_type == "ofc" and assessment_date < ofc_commencement:
        raise ValueError(
            f"assessment_date must be >= {ofc_commencement.isoformat()} (Cap. 571 Pt. IVA OFC commencement)."
        )

    for field_name, val in (
        ("general_partner_count", general_partner_count),
        ("limited_partner_count", limited_partner_count),
        ("record_retention_years", record_retention_years),
        ("individual_director_count", individual_director_count),
        ("independent_director_count", independent_director_count),
    ):
        if val < 0:
            raise ValueError(f"{field_name} must be >= 0.")

    for field_name, opt_val in (
        ("foreign_deregistration_days_after_reg", foreign_deregistration_days_after_reg),
        ("change_notice_days", change_notice_days),
        ("annual_return_days", annual_return_days),
        ("dissolution_notice_days", dissolution_notice_days),
        ("annual_report_months", annual_report_months),
        ("interim_report_months", interim_report_months),
    ):
        if opt_val is not None and opt_val < 0:
            raise ValueError(f"{field_name} must be >= 0.")

    if independent_director_count > individual_director_count:
        raise ValueError("independent_director_count cannot exceed individual_director_count.")

    redom_dereg_max = int(facts["redomiciliation_deregistration_days"])
    lpf_min_gp = int(facts["lpf_min_general_partners"])
    lpf_min_lp = int(facts["lpf_min_limited_partners"])
    lpf_min_total = int(facts["lpf_min_total_partners"])
    lpf_change_max = int(facts["lpf_change_notice_days"])
    lpf_annual_max = int(facts["lpf_annual_return_days"])
    lpf_dissolution_max = int(facts["lpf_dissolution_notice_days"])
    lpf_retention_min = int(facts["lpf_record_retention_years"])
    ofc_min_dir = int(facts["ofc_min_individual_directors"])
    ofc_min_indep = int(facts["ofc_min_independent_directors"])
    ofc_corp_dir_allowed = bool(facts["ofc_corporate_director_allowed"])
    ofc_annual_max_m = int(facts["ofc_annual_report_months"])
    ofc_interim_max_m = int(facts["ofc_interim_report_months"])

    redomiciliation_regime_active = assessment_date >= redom_commencement
    redomiciliation_deficiencies: list[str] = []
    if is_redomiciliation:
        if not redomiciliation_regime_active:
            redomiciliation_deficiencies.append("redomiciliation_before_2021_11_01")
        if foreign_deregistration_days_after_reg is None:
            redomiciliation_deficiencies.append("redomiciliation_deregistration_days_missing")
        elif foreign_deregistration_days_after_reg > redom_dereg_max:
            redomiciliation_deficiencies.append("redomiciliation_deregistration_late")
    redomiciliation_ok = len(redomiciliation_deficiencies) == 0

    structure_deficiencies: list[str] = []
    filing_deficiencies: list[str] = []

    if vehicle_type == "lpf":
        separate_legal_personality = bool(facts["lpf_separate_legal_personality"])
        regime_commencement_date = lpf_commencement.isoformat()
        total_partner_count = general_partner_count + limited_partner_count
        primary_form_refs = list(facts["lpf_primary_form_refs"])
        applicable_change_notice_days: int | None = lpf_change_max
        applicable_annual_return_days: int | None = lpf_annual_max
        applicable_dissolution_notice_days: int | None = lpf_dissolution_max
        applicable_record_retention_years: int | None = lpf_retention_min
        applicable_annual_report_months: int | None = None
        applicable_interim_report_months: int | None = None
        authority_note = str(facts["lpf_retention_advisory"])

        if general_partner_count < lpf_min_gp:
            structure_deficiencies.append("lpf_missing_general_partner")
        if limited_partner_count < lpf_min_lp:
            structure_deficiencies.append("lpf_missing_limited_partner")
        if total_partner_count < lpf_min_total:
            structure_deficiencies.append("lpf_below_min_two_partners")
        if not has_hk_registered_office:
            structure_deficiencies.append("lpf_missing_hk_registered_office")
        if not has_investment_manager:
            structure_deficiencies.append("lpf_missing_investment_manager")
        if not has_aml_responsible_person:
            structure_deficiencies.append("lpf_missing_aml_responsible_person")
        if not has_hk_auditor:
            structure_deficiencies.append("lpf_missing_hk_auditor")
        if record_retention_years < lpf_retention_min:
            structure_deficiencies.append("lpf_record_retention_below_6y")

        if change_notice_days is not None and change_notice_days > lpf_change_max:
            filing_deficiencies.append("lpf_change_notice_late")
        if annual_return_days is not None and annual_return_days > lpf_annual_max:
            filing_deficiencies.append("lpf_annual_return_late")
        if dissolution_notice_days is not None and dissolution_notice_days > lpf_dissolution_max:
            filing_deficiencies.append("lpf_dissolution_notice_late")
    else:
        separate_legal_personality = bool(facts["ofc_separate_legal_personality"])
        regime_commencement_date = ofc_commencement.isoformat()
        total_partner_count = 0
        primary_form_refs = list(facts["ofc_primary_form_refs"])
        applicable_change_notice_days = None
        applicable_annual_return_days = None
        applicable_dissolution_notice_days = None
        applicable_record_retention_years = None
        applicable_annual_report_months = ofc_annual_max_m
        applicable_interim_report_months = ofc_interim_max_m
        authority_note = str(facts["ofc_code_authority_note"])

        if individual_director_count < ofc_min_dir:
            structure_deficiencies.append("ofc_below_min_two_directors")
        if independent_director_count < ofc_min_indep:
            structure_deficiencies.append("ofc_missing_independent_director")
        if has_corporate_director and not ofc_corp_dir_allowed:
            structure_deficiencies.append("ofc_corporate_director_prohibited")
        if not has_sfc_type9_manager:
            structure_deficiencies.append("ofc_missing_sfc_type9_manager")
        if not has_qualified_custodian:
            structure_deficiencies.append("ofc_missing_qualified_custodian")
        if not custodian_independent_from_manager:
            structure_deficiencies.append("ofc_custodian_not_independent")

        if annual_report_months is not None and annual_report_months > ofc_annual_max_m:
            filing_deficiencies.append("ofc_annual_report_late")
        if interim_report_months is not None and interim_report_months > ofc_interim_max_m:
            filing_deficiencies.append("ofc_interim_report_late")

    structure_gates_ok = len(structure_deficiencies) == 0
    filing_deadlines_ok = len(filing_deficiencies) == 0
    deficiencies = structure_deficiencies + filing_deficiencies + redomiciliation_deficiencies
    all_gates_passed = structure_gates_ok and filing_deadlines_ok and redomiciliation_ok

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "lean_theorems": list(LEAN_THEOREMS),
        "vehicle_type": vehicle_type,
        "assessment_date": assessment_date.isoformat(),
        "regime_commencement_date": regime_commencement_date,
        "separate_legal_personality": separate_legal_personality,
        "is_public_ofc": is_public_ofc if vehicle_type == "ofc" else False,
        "is_redomiciliation": is_redomiciliation,
        "redomiciliation_regime_active": redomiciliation_regime_active,
        "redomiciliation_dereg_deadline_days": redom_dereg_max,
        "total_partner_count": total_partner_count,
        "applicable_change_notice_days": applicable_change_notice_days,
        "applicable_annual_return_days": applicable_annual_return_days,
        "applicable_dissolution_notice_days": applicable_dissolution_notice_days,
        "applicable_record_retention_years": applicable_record_retention_years,
        "applicable_annual_report_months": applicable_annual_report_months,
        "applicable_interim_report_months": applicable_interim_report_months,
        "structure_gates_ok": structure_gates_ok,
        "filing_deadlines_ok": filing_deadlines_ok,
        "redomiciliation_ok": redomiciliation_ok,
        "all_gates_passed": all_gates_passed,
        "primary_form_refs": primary_form_refs,
        "authority_note": authority_note,
        "deficiencies": deficiencies,
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def handle_hk_cap637_lpf_ofc_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    vehicle_type = req_enum(arguments, "vehicle_type", VEHICLE_TYPES)
    raw_assessment_date = arguments.get("assessment_date")
    if isinstance(raw_assessment_date, str) and (
        raw_assessment_date != raw_assessment_date.strip()
        or any(ch.isspace() for ch in raw_assessment_date)
    ):
        raise ValueError("assessment_date must not contain whitespace.")
    assessment_date = req_iso_date(raw_assessment_date, "assessment_date")
    is_redomiciliation = req_bool(arguments, "is_redomiciliation", default=False)
    foreign_deregistration_days_after_reg = _req_opt_int(
        arguments, "foreign_deregistration_days_after_reg", min_val=0
    )
    general_partner_count = req_int(arguments, "general_partner_count", default=0, min_val=0)
    limited_partner_count = req_int(arguments, "limited_partner_count", default=0, min_val=0)
    has_hk_registered_office = req_bool(arguments, "has_hk_registered_office", default=False)
    has_investment_manager = req_bool(arguments, "has_investment_manager", default=False)
    has_aml_responsible_person = req_bool(arguments, "has_aml_responsible_person", default=False)
    has_hk_auditor = req_bool(arguments, "has_hk_auditor", default=False)
    record_retention_years = req_int(arguments, "record_retention_years", default=0, min_val=0)
    change_notice_days = _req_opt_int(arguments, "change_notice_days", min_val=0)
    annual_return_days = _req_opt_int(arguments, "annual_return_days", min_val=0)
    dissolution_notice_days = _req_opt_int(arguments, "dissolution_notice_days", min_val=0)
    individual_director_count = req_int(arguments, "individual_director_count", default=0, min_val=0)
    independent_director_count = req_int(arguments, "independent_director_count", default=0, min_val=0)
    has_corporate_director = req_bool(arguments, "has_corporate_director", default=False)
    has_sfc_type9_manager = req_bool(arguments, "has_sfc_type9_manager", default=False)
    has_qualified_custodian = req_bool(arguments, "has_qualified_custodian", default=False)
    custodian_independent_from_manager = req_bool(
        arguments, "custodian_independent_from_manager", default=False
    )
    is_public_ofc = req_bool(arguments, "is_public_ofc", default=False)
    annual_report_months = _req_opt_int(arguments, "annual_report_months", min_val=0)
    interim_report_months = _req_opt_int(arguments, "interim_report_months", min_val=0)

    return eval_cap637_lpf_ofc(
        vehicle_type=vehicle_type,
        assessment_date=assessment_date,
        is_redomiciliation=is_redomiciliation,
        foreign_deregistration_days_after_reg=foreign_deregistration_days_after_reg,
        general_partner_count=general_partner_count,
        limited_partner_count=limited_partner_count,
        has_hk_registered_office=has_hk_registered_office,
        has_investment_manager=has_investment_manager,
        has_aml_responsible_person=has_aml_responsible_person,
        has_hk_auditor=has_hk_auditor,
        record_retention_years=record_retention_years,
        change_notice_days=change_notice_days,
        annual_return_days=annual_return_days,
        dissolution_notice_days=dissolution_notice_days,
        individual_director_count=individual_director_count,
        independent_director_count=independent_director_count,
        has_corporate_director=has_corporate_director,
        has_sfc_type9_manager=has_sfc_type9_manager,
        has_qualified_custodian=has_qualified_custodian,
        custodian_independent_from_manager=custodian_independent_from_manager,
        is_public_ofc=is_public_ofc,
        annual_report_months=annual_report_months,
        interim_report_months=interim_report_months,
    )


HANDLERS = {"hk_cap637_lpf_ofc_eval": handle_hk_cap637_lpf_ofc_eval}
