"""Cap. 553 Electronic Transactions Ordinance e-signature and Schedule 1 exclusions plugin."""

from __future__ import annotations

import datetime as dt
from typing import Any

from hk_rules_mcp.rules import fact_pin_for, load_fact_json, req_bool, req_enum, req_iso_date

PACK = "statutes"
TOOL = "hk_cap553_eto_esignature_eval"
RULE_ID = "hksar.cap553.eto_esignature_exclusions"
FACT_FILE = "facts/cap553_eto_esignature_exclusions.json"
VERIFICATION_TIER = "tier3_lean4_proved"

STATUTORY_CUTOFFS = {
    "cap553_eto_commencement": "2000-04-07",
    "cap553_amendment_2004_s6_two_tier": "2004-06-30",
    "cap553_amendment_2015_echeque_carveout": "2015-04-01",
    "cap553_amendment_2024_s5a_service": "2024-01-19",
}

MIN_DATE = "1900-01-01"
MAX_DATE = "2100-12-31"
DEFAULT_EXECUTION_DATE = "2026-12-26"

INSTRUMENT_TYPES = (
    "general_commercial",
    "will_codicil_testamentary",
    "trust_express",
    "trust_resulting_implied_constructive",
    "power_of_attorney",
    "stampable_instrument",
    "cap117_s5a_contract_note",
    "government_grant_or_lease",
    "land_registration_instrument",
    "immovable_property_disposition",
    "floating_charge_cap128_s2a",
    "oath_or_affidavit",
    "statutory_declaration",
    "court_judgment_or_order",
    "court_or_magistrate_warrant",
    "negotiable_instrument",
)

SCHEDULE1_ITEM_MAP: dict[str, int] = {
    "general_commercial": 0,
    "will_codicil_testamentary": 1,
    "trust_express": 2,
    "trust_resulting_implied_constructive": 0,
    "power_of_attorney": 3,
    "stampable_instrument": 4,
    "cap117_s5a_contract_note": 0,
    "government_grant_or_lease": 5,
    "land_registration_instrument": 6,
    "immovable_property_disposition": 7,
    "floating_charge_cap128_s2a": 8,
    "oath_or_affidavit": 9,
    "statutory_declaration": 10,
    "court_judgment_or_order": 11,
    "court_or_magistrate_warrant": 12,
    "negotiable_instrument": 13,
}

REQUIREMENT_KINDS = (
    "writing_s5",
    "service_s5a",
    "signature_s6",
    "original_form_s7",
    "retention_s8",
    "contract_formation_s17",
)

SIGNATURE_KINDS = (
    "none",
    "electronic_signature",
    "digital_signature_unrecognized",
    "digital_signature_recognized_cert",
)

REQUIREMENT_TO_SECTION: dict[str, str] = {
    "writing_s5": "5",
    "service_s5a": "5A",
    "signature_s6": "6",
    "original_form_s7": "7",
    "retention_s8": "8",
    "contract_formation_s17": "17",
}

LEAN_THEOREMS: tuple[str, ...] = (
    "HKRules.Rules.Commercial.ElectronicTransactions.eto_cutoff_dates_ordered",
    "HKRules.Rules.Commercial.ElectronicTransactions.schedule1_zero_iff_non_excluded_or_carveout",
    "HKRules.Rules.Commercial.ElectronicTransactions.schedule1_excluded_blocks_all_sections",
    "HKRules.Rules.Commercial.ElectronicTransactions.echeque_carveout_effective_2015_04_01",
    "HKRules.Rules.Commercial.ElectronicTransactions.carveouts_not_excluded_by_schedule1",
    "HKRules.Rules.Commercial.ElectronicTransactions.gov_transaction_requires_recognized_cert",
    "HKRules.Rules.Commercial.ElectronicTransactions.plain_esignature_fails_for_government",
    "HKRules.Rules.Commercial.ElectronicTransactions.pre2004_s6_requires_recognized_cert",
    "HKRules.Rules.Commercial.ElectronicTransactions.pre2004_never_applies_s6_1a_regime",
    "HKRules.Rules.Commercial.ElectronicTransactions.s6_gov_satisfied_implies_private_satisfied",
    "HKRules.Rules.Commercial.ElectronicTransactions.schedule2_excludes_ss5_to_8_but_not_s17",
    "HKRules.Rules.Commercial.ElectronicTransactions.before_eto_commencement_never_satisfied",
    "HKRules.Rules.Commercial.ElectronicTransactions.s5a_before_2004_never_satisfied",
    "HKRules.Rules.Commercial.ElectronicTransactions.effective_flags_monotone_in_date",
)

_ALLOWED_KEYS = frozenset(
    {
        "execution_date",
        "instrument_type",
        "requirement_kind",
        "party_is_government_entity",
        "signature_kind",
        "identifies_and_approves",
        "method_reliable_appropriate",
        "recipient_consents",
        "cert_valid_at_signing",
        "used_within_cert_terms",
        "accessible_for_reference",
        "integrity_assured",
        "format_accurate",
        "origin_dest_time_retained",
        "express_rule_permits_override",
        "in_schedule2_court_proceeding",
        "is_non_negotiable_cheque",
    }
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": TOOL,
        "description": (
            "Cap. 553 Electronic Transactions Ordinance ss. 3, 5, 5A, 6(1)-(2), 7, 8, 17 and Schedule 1 "
            "(items 1-13) evaluator. Routes private e-signature vs. s. 6(1A) government-facing recognized "
            "digital signature, Schedule 1 exclusions (with trust and Cap. 117 s. 5A contract note carve-outs), "
            "Schedule 2 court-proceeding exclusions, and 2000-04-07 / 2004-06-30 / 2024-01-19 cutoffs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "execution_date": {
                    "type": "string",
                    "format": "date",
                    "description": (
                        "Execution or event date in YYYY-MM-DD (1900-01-01 to 2100-12-31, "
                        "default 2026-12-26). Routes 2000-04-07, 2004-06-30 and 2024-01-19 cutoffs."
                    ),
                },
                "instrument_type": {
                    "type": "string",
                    "enum": list(INSTRUMENT_TYPES),
                    "description": "Document or transaction category tested against Cap. 553 Schedule 1 (items 1-13).",
                },
                "requirement_kind": {
                    "type": "string",
                    "enum": list(REQUIREMENT_KINDS),
                    "description": "Statutory requirement under Cap. 553 (default 'signature_s6').",
                },
                "party_is_government_entity": {
                    "type": "boolean",
                    "description": (
                        "True if either signer or recipient is or acts on behalf of a government entity "
                        "(triggers s. 6(1A) recognized digital signature requirement; default false)."
                    ),
                },
                "signature_kind": {
                    "type": "string",
                    "enum": list(SIGNATURE_KINDS),
                    "description": "Signature method applied (default 'electronic_signature').",
                },
                "identifies_and_approves": {
                    "type": "boolean",
                    "description": "s. 6(1)(c): identifies signer and indicates authentication or approval (default true).",
                },
                "method_reliable_appropriate": {
                    "type": "boolean",
                    "description": "s. 6(1)(d): reliable and appropriate for the purpose (default true).",
                },
                "recipient_consents": {
                    "type": "boolean",
                    "description": "s. 6(1)(e): recipient consents to the method (default true).",
                },
                "cert_valid_at_signing": {
                    "type": "boolean",
                    "description": "s. 6(1A)(b): generated within validity period of a recognized certificate (default false).",
                },
                "used_within_cert_terms": {
                    "type": "boolean",
                    "description": "s. 6(1A)(c): used in accordance with terms of recognized certificate (default false).",
                },
                "accessible_for_reference": {
                    "type": "boolean",
                    "description": "ss. 5, 5A, 7, 8(1)(a): accessible so as to be usable for subsequent reference (default true).",
                },
                "integrity_assured": {
                    "type": "boolean",
                    "description": "s. 7: reliable assurance of integrity since final form (default true).",
                },
                "format_accurate": {
                    "type": "boolean",
                    "description": "s. 8(1)(b): retained in original format or accurate representation (default true).",
                },
                "origin_dest_time_retained": {
                    "type": "boolean",
                    "description": "s. 8(1)(c): origin, destination, date and time metadata retained (default true).",
                },
                "express_rule_permits_override": {
                    "type": "boolean",
                    "description": "s. 3 / s. 13: another rule of law expressly permits electronic form despite Sch. 1/2 (default false).",
                },
                "in_schedule2_court_proceeding": {
                    "type": "boolean",
                    "description": "True if arising in a Schedule 2 court proceeding (excludes ss. 5, 5A, 6, 7, 8; not s. 17; default false).",
                },
                "is_non_negotiable_cheque": {
                    "type": "boolean",
                    "description": (
                        "For negotiable_instrument: true if the cheque bears the words 'not negotiable' "
                        "(carved out from Sch. 1 item 13 from 2015-04-01 under L.N. 141 of 2014; default false)."
                    ),
                },
            },
            "required": ["instrument_type"],
            "additionalProperties": False,
        },
    }
]


def _check_date_bounds(raw: str, field: str) -> dt.date:
    if not isinstance(raw, str):
        raise ValueError(f"{field} must be a YYYY-MM-DD string.")
    parsed = req_iso_date(raw, field)
    if raw != parsed.isoformat():
        raise ValueError(f"{field} must be strict canonical YYYY-MM-DD with no surrounding whitespace.")
    if not (MIN_DATE <= raw <= MAX_DATE):
        raise ValueError(f"{field} must be between {MIN_DATE} and {MAX_DATE}.")
    return parsed


def eval_cap553_eto_esignature(
    *,
    instrument_type: str,
    execution_date: str = DEFAULT_EXECUTION_DATE,
    requirement_kind: str = "signature_s6",
    party_is_government_entity: bool = False,
    signature_kind: str = "electronic_signature",
    identifies_and_approves: bool = True,
    method_reliable_appropriate: bool = True,
    recipient_consents: bool = True,
    cert_valid_at_signing: bool = False,
    used_within_cert_terms: bool = False,
    accessible_for_reference: bool = True,
    integrity_assured: bool = True,
    format_accurate: bool = True,
    origin_dest_time_retained: bool = True,
    express_rule_permits_override: bool = False,
    in_schedule2_court_proceeding: bool = False,
    is_non_negotiable_cheque: bool = False,
) -> dict[str, Any]:
    """Evaluate Cap. 553 ss. 5, 5A, 6, 7, 8, 17 and Schedule 1/2 exclusions."""
    # Load and wire every parameter from the pinned fact JSON.
    facts = load_fact_json(FACT_FILE)
    expected_item_count = int(facts["schedule1_item_count"])
    raw_items = facts["schedule1_items"]
    if len(raw_items) != expected_item_count:
        raise ValueError("Pinned Cap. 553 facts schedule1_item_count mismatch.")
    fact_sch1_map: dict[str, int] = {str(entry["slug"]): int(entry["item"]) for entry in raw_items}
    fact_carveouts = {str(slug) for slug in facts["schedule1_carveouts"]}
    if fact_carveouts & set(fact_sch1_map.keys()):
        raise ValueError("Pinned Cap. 553 facts carveouts collide with excluded Schedule 1 items.")
    eto_commencement = req_iso_date(facts["commencement_ss3_5_6_7_8_sch1"], "commencement_ss3_5_6_7_8_sch1")
    amendment_2004_cutoff = req_iso_date(facts["amendment_2004_s6_two_tier_date"], "amendment_2004_s6_two_tier_date")
    amendment_2015_echeque_cutoff = req_iso_date(
        facts["amendment_2015_echeque_carveout_date"], "amendment_2015_echeque_carveout_date"
    )
    amendment_2024_s5a_cutoff = req_iso_date(
        facts["amendment_2024_s5a_service_date"], "amendment_2024_s5a_service_date"
    )
    sch1_sections = {str(s) for s in facts["excluded_sections_schedule1"]}
    sch2_sections = {str(s) for s in facts["excluded_sections_schedule2"]}

    exec_dt = _check_date_bounds(execution_date, "execution_date")
    inst = req_enum({"instrument_type": instrument_type}, "instrument_type", INSTRUMENT_TYPES)
    req_kind = req_enum({"requirement_kind": requirement_kind}, "requirement_kind", REQUIREMENT_KINDS)
    sig_kind = req_enum({"signature_kind": signature_kind}, "signature_kind", SIGNATURE_KINDS)

    party_gov = req_bool({"party_is_government_entity": party_is_government_entity}, "party_is_government_entity", default=False)
    ident = req_bool({"identifies_and_approves": identifies_and_approves}, "identifies_and_approves", default=True)
    reliable = req_bool({"method_reliable_appropriate": method_reliable_appropriate}, "method_reliable_appropriate", default=True)
    consent = req_bool({"recipient_consents": recipient_consents}, "recipient_consents", default=True)
    cert_valid = req_bool({"cert_valid_at_signing": cert_valid_at_signing}, "cert_valid_at_signing", default=False)
    cert_terms = req_bool({"used_within_cert_terms": used_within_cert_terms}, "used_within_cert_terms", default=False)
    accessible = req_bool({"accessible_for_reference": accessible_for_reference}, "accessible_for_reference", default=True)
    integrity = req_bool({"integrity_assured": integrity_assured}, "integrity_assured", default=True)
    fmt_acc = req_bool({"format_accurate": format_accurate}, "format_accurate", default=True)
    meta_ret = req_bool({"origin_dest_time_retained": origin_dest_time_retained}, "origin_dest_time_retained", default=True)
    override = req_bool({"express_rule_permits_override": express_rule_permits_override}, "express_rule_permits_override", default=False)
    in_sch2 = req_bool({"in_schedule2_court_proceeding": in_schedule2_court_proceeding}, "in_schedule2_court_proceeding", default=False)
    non_neg_cheque = req_bool({"is_non_negotiable_cheque": is_non_negotiable_cheque}, "is_non_negotiable_cheque", default=False)

    eto_in_force = exec_dt >= eto_commencement
    two_tier_s6 = exec_dt >= amendment_2004_cutoff
    echeque_in_force = exec_dt >= amendment_2015_echeque_cutoff
    s5a_in_force = exec_dt >= amendment_2004_cutoff
    s5a_2024 = exec_dt >= amendment_2024_s5a_cutoff

    section_code = REQUIREMENT_TO_SECTION[req_kind]
    echeque_carveout = echeque_in_force and (inst == "negotiable_instrument") and non_neg_cheque
    if inst == "general_commercial" or inst in fact_carveouts or echeque_carveout:
        sch1_item = 0
    else:
        sch1_item = fact_sch1_map[inst]
    sch1_excl = (sch1_item != 0) and (section_code in sch1_sections)
    sch2_excl = in_sch2 and (section_code in sch2_sections)
    excl = (sch1_excl or sch2_excl) and (not override)
    req_recog = (req_kind == "signature_s6") and (party_gov or (not two_tier_s6))
    req_sch3 = req_kind == "service_s5a"
    single_copy = req_sch3 and s5a_2024 and (not excl) and accessible

    if req_kind == "signature_s6":
        if not eto_in_force:
            sig_regime = "not_applicable_pre_eto"
        elif excl:
            sig_regime = "excluded_wet_ink_required"
        elif not two_tier_s6:
            sig_regime = "s6_pre2004_recognized_digital_sig"
        elif party_gov:
            sig_regime = "s6_1a_government_recognized_digital_sig"
        else:
            sig_regime = "s6_1_private_electronic_sig"
    else:
        sig_regime = "not_applicable"

    if not eto_in_force:
        sat, reason = False, "eto_not_in_force"
    elif excl:
        sat, reason = False, ("excluded_schedule1" if sch1_excl else "excluded_schedule2")
    elif req_kind == "writing_s5":
        sat, reason = (True, "ok_s5") if accessible else (False, "fail_s5_accessibility")
    elif req_kind == "service_s5a":
        if not s5a_in_force:
            sat, reason = False, "fail_s5a_not_in_force"
        elif accessible:
            sat, reason = True, "ok_s5a"
        else:
            sat, reason = False, "fail_s5a_accessibility"
    elif req_kind == "signature_s6":
        if req_recog:
            if sig_kind != "digital_signature_recognized_cert":
                sat, reason = False, "fail_s6_recognized_cert_required"
            elif not (cert_valid and cert_terms):
                sat, reason = False, "fail_s6_cert_invalid_or_terms"
            else:
                sat = True
                reason = "ok_s6_pre2004_digital_sig" if (not two_tier_s6) else "ok_s6_1a_digital_sig"
        else:
            if sig_kind == "none":
                sat, reason = False, "fail_s6_missing_signature"
            elif not ident:
                sat, reason = False, "fail_s6_identity_or_approval"
            elif not reliable:
                sat, reason = False, "fail_s6_reliability"
            elif not consent:
                sat, reason = False, "fail_s6_recipient_consent"
            else:
                sat, reason = True, "ok_s6_1_electronic_sig"
    elif req_kind == "original_form_s7":
        if not integrity:
            sat, reason = False, "fail_s7_integrity"
        elif not accessible:
            sat, reason = False, "fail_s7_accessibility"
        else:
            sat, reason = True, "ok_s7"
    elif req_kind == "retention_s8":
        if not accessible:
            sat, reason = False, "fail_s8_accessibility"
        elif not fmt_acc:
            sat, reason = False, "fail_s8_format_accuracy"
        elif not meta_ret:
            sat, reason = False, "fail_s8_metadata_missing"
        else:
            sat, reason = True, "ok_s8"
    else:
        sat, reason = True, "ok_s17"

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "execution_date": exec_dt.isoformat(),
        "instrument_type": inst,
        "requirement_kind": req_kind,
        "party_is_government_entity": party_gov,
        "signature_kind": sig_kind,
        "eto_in_force": eto_in_force,
        "two_tier_s6_in_force": two_tier_s6,
        "echeque_carveout_in_force": echeque_in_force,
        "s5a_in_force": s5a_in_force,
        "s5a_2024_expanded_in_force": s5a_2024,
        "schedule1_item_number": sch1_item,
        "schedule1_excluded": sch1_excl,
        "schedule2_excluded": sch2_excl,
        "excluded_by_schedule": excl,
        "requires_recognized_digital_sig": req_recog,
        "requires_schedule3_listing": req_sch3,
        "s5a_single_copy_allowed": single_copy,
        "satisfied": sat,
        "reason_code": reason,
        "signature_regime": sig_regime,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def handle_cap553_eto_esignature(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be a JSON object.")
    extra = sorted(set(arguments.keys()) - _ALLOWED_KEYS)
    if extra:
        raise ValueError(f"Unsupported argument(s): {', '.join(extra)}")
    raw_date = arguments.get("execution_date", DEFAULT_EXECUTION_DATE)
    if not isinstance(raw_date, str):
        raise ValueError("execution_date must be a YYYY-MM-DD string.")
    return eval_cap553_eto_esignature(
        instrument_type=req_enum(arguments, "instrument_type", INSTRUMENT_TYPES),
        execution_date=raw_date,
        requirement_kind=req_enum(arguments, "requirement_kind", REQUIREMENT_KINDS, default="signature_s6"),
        party_is_government_entity=req_bool(arguments, "party_is_government_entity", default=False),
        signature_kind=req_enum(arguments, "signature_kind", SIGNATURE_KINDS, default="electronic_signature"),
        identifies_and_approves=req_bool(arguments, "identifies_and_approves", default=True),
        method_reliable_appropriate=req_bool(arguments, "method_reliable_appropriate", default=True),
        recipient_consents=req_bool(arguments, "recipient_consents", default=True),
        cert_valid_at_signing=req_bool(arguments, "cert_valid_at_signing", default=False),
        used_within_cert_terms=req_bool(arguments, "used_within_cert_terms", default=False),
        accessible_for_reference=req_bool(arguments, "accessible_for_reference", default=True),
        integrity_assured=req_bool(arguments, "integrity_assured", default=True),
        format_accurate=req_bool(arguments, "format_accurate", default=True),
        origin_dest_time_retained=req_bool(arguments, "origin_dest_time_retained", default=True),
        express_rule_permits_override=req_bool(arguments, "express_rule_permits_override", default=False),
        in_schedule2_court_proceeding=req_bool(arguments, "in_schedule2_court_proceeding", default=False),
        is_non_negotiable_cheque=req_bool(arguments, "is_non_negotiable_cheque", default=False),
    )


HANDLERS = {TOOL: handle_cap553_eto_esignature}
