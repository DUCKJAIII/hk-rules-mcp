"""Estate Agents Ordinance (Cap. 511) & Cap. 511A/B/C/D licensing, forms, retention, and penalty gates."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_int, req_iso_date

PACK = "statutes"
TOOL = "hk_cap511_estate_agents_eval"
FACT_FILE = "facts/cap511_estate_agents_gates.json"

ACTIVITY_SCOPES: tuple[str, ...] = ("local_hk", "non_local_only")
LICENCE_TYPES: tuple[str, ...] = (
    "none",
    "salesperson_s",
    "estate_agent_individual_e",
    "estate_agent_company_e",
)
PROPERTY_TYPES: tuple[str, ...] = ("hk_residential", "hk_non_residential", "outside_hk")
CLIENT_ROLES: tuple[str, ...] = ("vendor", "purchaser", "landlord", "tenant")

MIN_DATE = "1997-01-01"
MAX_DATE = "2099-12-31"
MAX_CENTS = 10_000_000_000_000
MAX_OFFICES = 10_000
MAX_MONTHS = 1_200
MAX_DAYS = 3_650

CAP511_LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Property.EstateAgentsGates.cap511b_exemption_iff_non_local_and_disclaimer",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_s_licence_cannot_act_as_independent_principal",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_e_licence_satisfies_licence_sufficiency",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_s55_exposure_iff_unlicensed_or_independent_s",
    "HKRules.Rules.Property.EstateAgentsGates.cap511a_spob_compliant_requires_all_offices_displayed_and_managed",
    "HKRules.Rules.Property.EstateAgentsGates.cap511c_prescribed_forms_hk_residential_bijective",
    "HKRules.Rules.Property.EstateAgentsGates.cap511c_vendor_landlord_7wd_boundary",
    "HKRules.Rules.Property.EstateAgentsGates.cap511c_dual_agency_requires_both_disclosures",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_s45_bar_without_licence_or_signed_res_form",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_s49_dispute_cap_300k_and_consent",
    "HKRules.Rules.Property.EstateAgentsGates.cap511c_retention_36_months_exact_boundary",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_s30_fine_and_suspension_caps_exact",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_s31_appeal_window_21_days_exact",
    "HKRules.Rules.Property.EstateAgentsGates.cap511_all_gates_implies_every_subgate",
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": TOOL,
        "description": (
            "Evaluates Estate Agents Ordinance (Cap. 511) and Cap. 511A/B/C/D gates: "
            "E-licence vs. S-licence vs. Cap. 511B non-local exemption and SPOB rules, "
            "mandatory residential Forms 1-6 and dual-agency commission disclosure, "
            "s. 45 commission-action bar, s. 49 / Cap. 511D s. 3 HK$300,000 dispute cap, 3-year record retention, "
            "s. 30 HK$300,000 fine / 24-month suspension ceilings, and s. 31(1) 21-day appeal window."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "activity_scope": {"type": "string", "enum": list(ACTIVITY_SCOPES)},
                "licence_type": {"type": "string", "enum": list(LICENCE_TYPES)},
                "is_independent_principal": {"type": "boolean", "default": False},
                "has_licensed_supervisor": {"type": "boolean", "default": False},
                "non_local_disclaimer_stated": {"type": "boolean", "default": False},
                "places_of_business_count": {"type": "integer", "minimum": 0, "maximum": MAX_OFFICES, "default": 1},
                "valid_spob_count": {"type": "integer", "minimum": 0, "maximum": MAX_OFFICES, "default": 1},
                "spob_displayed_at_all_offices": {"type": "boolean", "default": True},
                "has_office_manager_per_place": {"type": "boolean", "default": True},
                "is_undischarged_bankrupt": {"type": "boolean", "default": False},
                "has_corporate_bankrupt_director": {"type": "boolean", "default": False},
                "property_type": {"type": "string", "enum": list(PROPERTY_TYPES), "default": "hk_residential"},
                "role": {"type": "string", "enum": list(CLIENT_ROLES), "default": "vendor"},
                "is_dual_agency": {"type": "boolean", "default": False},
                "info_form_provided": {"type": "boolean", "default": True},
                "agency_agreement_signed": {"type": "boolean", "default": True},
                "days_to_vendor_landlord_signing": {"type": "integer", "minimum": 0, "maximum": MAX_DAYS},
                "dual_agency_written_disclosure_signed": {"type": "boolean", "default": False},
                "dual_agency_other_party_commission_disclosed": {"type": "boolean", "default": False},
                "commission_claim_cents": {"type": "integer", "minimum": 0, "maximum": MAX_CENTS, "default": 0},
                "both_parties_consent_eaa_dispute": {"type": "boolean", "default": False},
                "retained_months": {"type": "integer", "minimum": 0, "maximum": MAX_MONTHS, "default": 36},
                "proposed_disciplinary_fine_cents": {"type": "integer", "minimum": 0, "maximum": MAX_CENTS, "default": 0},
                "proposed_suspension_months": {"type": "integer", "minimum": 0, "maximum": MAX_MONTHS, "default": 0},
                "notice_date": {"type": "string", "format": "date"},
                "appeal_filed_date": {"type": "string", "format": "date"},
            },
            "required": ["activity_scope", "licence_type"],
            "additionalProperties": False,
        },
    }
]


def _req_bounded_date(raw: Any, field: str) -> date:
    day = req_iso_date(raw, field)
    iso = day.isoformat()
    if iso != raw or iso < MIN_DATE or iso > MAX_DATE:
        raise ValueError(f"{field} must use YYYY-MM-DD between {MIN_DATE} and {MAX_DATE}.")
    return day


_ALLOWED_KEYS: frozenset[str] = frozenset(TOOLS[0]["inputSchema"]["properties"].keys())


def eval_cap511_estate_agents(arguments: dict[str, Any]) -> dict[str, Any]:
    unknown_keys = sorted(set(arguments.keys()) - _ALLOWED_KEYS)
    if unknown_keys:
        raise ValueError(f"Unexpected field(s): {', '.join(unknown_keys)}")
    facts = load_fact_json(FACT_FILE)

    activity_scope = req_enum(arguments, "activity_scope", ACTIVITY_SCOPES)
    licence_type = req_enum(arguments, "licence_type", LICENCE_TYPES)
    is_independent_principal = req_bool(arguments, "is_independent_principal", default=False)
    has_licensed_supervisor = req_bool(arguments, "has_licensed_supervisor", default=False)
    non_local_disclaimer_stated = req_bool(arguments, "non_local_disclaimer_stated", default=False)

    places_of_business_count = req_int(arguments, "places_of_business_count", default=1, min_val=0, max_val=MAX_OFFICES)
    valid_spob_count = req_int(arguments, "valid_spob_count", default=1, min_val=0, max_val=MAX_OFFICES)
    if valid_spob_count > places_of_business_count:
        raise ValueError("valid_spob_count cannot exceed places_of_business_count.")

    spob_displayed_at_all_offices = req_bool(arguments, "spob_displayed_at_all_offices", default=True)
    has_office_manager_per_place = req_bool(arguments, "has_office_manager_per_place", default=True)
    is_undischarged_bankrupt = req_bool(arguments, "is_undischarged_bankrupt", default=False)
    has_corporate_bankrupt_director = req_bool(arguments, "has_corporate_bankrupt_director", default=False)

    property_type = req_enum(arguments, "property_type", PROPERTY_TYPES, default="hk_residential")
    if activity_scope == "non_local_only" and property_type != "outside_hk":
        raise ValueError("activity_scope='non_local_only' is incompatible with Hong Kong property_type.")
    role = req_enum(arguments, "role", CLIENT_ROLES, default="vendor")
    is_dual_agency = req_bool(arguments, "is_dual_agency", default=False)
    info_form_provided = req_bool(arguments, "info_form_provided", default=True)
    agency_agreement_signed = req_bool(arguments, "agency_agreement_signed", default=True)

    days_to_signing: int | None = None
    if arguments.get("days_to_vendor_landlord_signing") is not None:
        days_to_signing = req_int(arguments, "days_to_vendor_landlord_signing", min_val=0, max_val=MAX_DAYS)

    dual_written = req_bool(arguments, "dual_agency_written_disclosure_signed", default=False)
    dual_comm = req_bool(arguments, "dual_agency_other_party_commission_disclosed", default=False)
    commission_claim_cents = req_int(arguments, "commission_claim_cents", default=0, min_val=0, max_val=MAX_CENTS)
    both_consent = req_bool(arguments, "both_parties_consent_eaa_dispute", default=False)

    retained_months = req_int(arguments, "retained_months", default=36, min_val=0, max_val=MAX_MONTHS)
    proposed_fine_cents = req_int(arguments, "proposed_disciplinary_fine_cents", default=0, min_val=0, max_val=MAX_CENTS)
    proposed_suspension_months = req_int(arguments, "proposed_suspension_months", default=0, min_val=0, max_val=MAX_MONTHS)

    notice_date: date | None = None
    appeal_filed_date: date | None = None
    if arguments.get("notice_date") is not None:
        notice_date = _req_bounded_date(arguments.get("notice_date"), "notice_date")
    if arguments.get("appeal_filed_date") is not None:
        if notice_date is None:
            raise ValueError("appeal_filed_date requires notice_date.")
        appeal_filed_date = _req_bounded_date(arguments.get("appeal_filed_date"), "appeal_filed_date")
        if appeal_filed_date < notice_date:
            raise ValueError("appeal_filed_date cannot precede notice_date.")

    s30_max_fine = int(facts["s30_max_disciplinary_fine_cents"])
    s30_max_susp = int(facts["s30_max_suspension_months"])
    s31_window = int(facts["s31_appeal_window_days"])
    s49_cap = int(facts["s49_commission_dispute_cap_cents"])
    s55_max_fine = int(facts["s55_max_criminal_fine_indictment_cents"])
    s55_max_impr = int(facts["s55_max_criminal_imprisonment_months"])
    max_vl_wd = int(facts["cap511c_vendor_landlord_signing_working_days"])
    min_ret_years = int(facts["cap511c_min_retention_years"])
    min_ret_months = int(facts["cap511c_min_retention_months"])
    forms = facts["prescribed_forms"]

    # 1. Licensing & SPOB gates
    cap511b_exemption_applies = (activity_scope == "non_local_only") and non_local_disclaimer_stated
    is_e_licence = licence_type in ("estate_agent_individual_e", "estate_agent_company_e")
    is_s_licence = licence_type == "salesperson_s"

    if cap511b_exemption_applies or is_e_licence:
        licence_sufficient = True
    elif is_s_licence:
        licence_sufficient = (not is_independent_principal) and has_licensed_supervisor
    else:
        licence_sufficient = False

    spob_required = (not cap511b_exemption_applies) and is_e_licence and (places_of_business_count > 0)
    if spob_required:
        spob_compliant = (
            (valid_spob_count == places_of_business_count)
            and spob_displayed_at_all_offices
            and has_office_manager_per_place
        )
    else:
        spob_compliant = True

    unlicensed_exposure = (not cap511b_exemption_applies) and (
        (licence_type == "none")
        or (is_s_licence and (is_independent_principal or (not has_licensed_supervisor)))
    )
    max_crim_fine = s55_max_fine if unlicensed_exposure else 0
    max_crim_impr = s55_max_impr if unlicensed_exposure else 0

    if licence_type == "estate_agent_company_e":
        fit_and_proper_adverse = has_corporate_bankrupt_director
    elif is_e_licence or is_s_licence:
        fit_and_proper_adverse = is_undischarged_bankrupt
    else:
        fit_and_proper_adverse = is_undischarged_bankrupt or has_corporate_bankrupt_director

    licensing_compliant = licence_sufficient and spob_compliant

    # 2. Prescribed Forms 1-6, dual-agency disclosure, s. 45 bar, s. 49 dispute cap
    is_hk_res = property_type == "hk_residential"
    if not is_hk_res:
        required_info_form = "none"
        required_agency_form = "none"
    elif role == "vendor":
        required_info_form = str(forms["property_info_sale"])
        required_agency_form = str(forms["agency_vendor"])
    elif role == "purchaser":
        required_info_form = str(forms["property_info_sale"])
        required_agency_form = str(forms["agency_purchaser"])
    elif role == "landlord":
        required_info_form = str(forms["property_info_lease"])
        required_agency_form = str(forms["agency_landlord"])
    else:
        required_info_form = str(forms["property_info_lease"])
        required_agency_form = str(forms["agency_tenant"])

    if is_hk_res and role in ("vendor", "landlord") and days_to_signing is not None:
        vl_timing_ok = days_to_signing <= max_vl_wd
    else:
        vl_timing_ok = True

    info_form_compliant = (not is_hk_res) or info_form_provided
    agency_form_compliant = (not is_hk_res) or (agency_agreement_signed and vl_timing_ok)
    dual_agency_disclosure_compliant = (not (is_hk_res and is_dual_agency)) or (dual_written and dual_comm)
    can_sue_s45 = licence_sufficient and ((not is_hk_res) or agency_agreement_signed)
    comm_within_s49 = commission_claim_cents <= s49_cap
    eaa_dispute_eligible_s49 = is_e_licence and can_sue_s45 and comm_within_s49 and both_consent

    # 3. Record retention (Cap. 511C ss. 8, 12(4))
    retention_compliant = retained_months >= min_ret_months

    # 4. Disciplinary penalty ceiling, suspension & appeal window (Cap. 511 ss. 30, 31)
    fine_within_s30 = proposed_fine_cents <= s30_max_fine
    suspension_within_s30 = proposed_suspension_months <= s30_max_susp

    appeal_deadline_date: str | None = None
    appeal_days_elapsed: int | None = None
    appeal_timely: bool | None = None
    if notice_date is not None:
        appeal_deadline_date = (notice_date + timedelta(days=s31_window)).isoformat()
        if appeal_filed_date is not None:
            appeal_days_elapsed = (appeal_filed_date - notice_date).days
            appeal_timely = appeal_days_elapsed <= s31_window

    all_gates_compliant = (
        licensing_compliant
        and info_form_compliant
        and agency_form_compliant
        and dual_agency_disclosure_compliant
        and retention_compliant
        and fine_within_s30
        and suspension_within_s30
        and (appeal_timely is not False)
    )

    return {
        "ok": True,
        "rule_id": "cap511.estate_agents_gates",
        "regime_applied": "cap511_cap511abc_structural",
        "verification_tier": "tier3_lean4_proved",
        "activity_scope": activity_scope,
        "licence_type": licence_type,
        "property_type": property_type,
        "role": role,
        "cap511b_exemption_applies": cap511b_exemption_applies,
        "licence_sufficient": licence_sufficient,
        "spob_required": spob_required,
        "spob_compliant": spob_compliant,
        "unlicensed_criminal_exposure_s55": unlicensed_exposure,
        "max_criminal_fine_s55_cents": max_crim_fine,
        "max_criminal_imprisonment_s55_months": max_crim_impr,
        "fit_and_proper_adverse_flag": fit_and_proper_adverse,
        "licensing_compliant": licensing_compliant,
        "required_info_form": required_info_form,
        "required_agency_form": required_agency_form,
        "info_form_compliant": info_form_compliant,
        "vendor_landlord_timing_ok": vl_timing_ok,
        "agency_form_compliant": agency_form_compliant,
        "dual_agency_disclosure_compliant": dual_agency_disclosure_compliant,
        "can_sue_for_commission_s45": can_sue_s45,
        "commission_within_s49_cap": comm_within_s49,
        "eaa_dispute_determination_eligible_s49": eaa_dispute_eligible_s49,
        "min_retention_years": min_ret_years,
        "min_retention_months": min_ret_months,
        "retention_compliant": retention_compliant,
        "s30_max_fine_cents": s30_max_fine,
        "fine_within_s30_cap": fine_within_s30,
        "s30_max_suspension_months": s30_max_susp,
        "suspension_within_s30_cap": suspension_within_s30,
        "s31_appeal_window_days": s31_window,
        "appeal_deadline_date": appeal_deadline_date,
        "appeal_days_elapsed": appeal_days_elapsed,
        "appeal_timely": appeal_timely,
        "all_gates_compliant": all_gates_compliant,
        "lean_theorems": list(CAP511_LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


HANDLERS = {TOOL: eval_cap511_estate_agents}
