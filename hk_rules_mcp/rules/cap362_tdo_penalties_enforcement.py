"""Cap. 362 Trade Descriptions Ordinance scope, penalties, limitation & civil action plugin."""

from __future__ import annotations

import calendar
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

PACK = "statutes"
FACT_FILE = "facts/cap362_tdo_penalties_enforcement.json"
RULE_ID = "cap362.tdo.penalties_enforcement"
# Every input path is modelled by `evalTdo` in HKRules/Rules/Commercial/TradeDescriptions.lean
# and differential-tested by tests/suites/test_cap362_tdo_penalties_enforcement_lean_parity.py.
VERIFICATION_TIER = "tier3_lean4_proved"
LEAN_THEOREMS = (
    "HKRules.Rules.Commercial.TradeDescriptions.addYears_month_end_clamp",
    "HKRules.Rules.Commercial.TradeDescriptions.addYears_monotone_years",
    "HKRules.Rules.Commercial.TradeDescriptions.pre_2013_goods_only_in_scope",
    "HKRules.Rules.Commercial.TradeDescriptions.sch3_does_not_exempt_s7_goods",
    "HKRules.Rules.Commercial.TradeDescriptions.sch3_exclusion_takes_precedence_and_zeroes_penalties",
    "HKRules.Rules.Commercial.TradeDescriptions.sch4_exclusion_blocks_scope_and_zeroes_penalties",
    "HKRules.Rules.Commercial.TradeDescriptions.regulator_routing_exact",
    "HKRules.Rules.Commercial.TradeDescriptions.s19_deadline_is_exact_min",
    "HKRules.Rules.Commercial.TradeDescriptions.s19_time_barred_iff_strictly_after_deadline",
    "HKRules.Rules.Commercial.TradeDescriptions.s19_discovery_monotonicity",
    "HKRules.Rules.Commercial.TradeDescriptions.s18_indictment_strictly_dominates_summary",
    "HKRules.Rules.Commercial.TradeDescriptions.s30l_undertaking_precludes_iff_in_scope",
    "HKRules.Rules.Commercial.TradeDescriptions.s36_contracting_out_void_and_forum_tiers",
)
STATUTORY_CUTOFFS = {
    "cap362_unfair_trade_practices_commencement": "2013-07-19",
    "cap338_cap336_civil_forum_limits_2018": "2018-12-03",
}

ORDINANCE_FROM = dt.date(1981, 4, 1)
LAST_ALLOWED_DATE = dt.date(2099, 12, 31)
MAX_LOSS_CENTS = 10_000_000_000_000

CONDUCT_TYPES = (
    "false_td_goods",
    "false_td_services",
    "misleading_omission",
    "aggressive_practice",
    "bait_advertising",
    "bait_and_switch",
    "wrongly_accepting_payment",
)
SECTION_CITES = {
    "false_td_goods": "s. 7",
    "false_td_services": "s. 7A",
    "misleading_omission": "s. 13E",
    "aggressive_practice": "s. 13F",
    "bait_advertising": "s. 13G",
    "bait_and_switch": "s. 13H",
    "wrongly_accepting_payment": "s. 13I",
}
EXEMPT_PERSONS = (
    "none",
    "cpa",
    "solicitor",
    "barrister",
    "doctor",
    "dentist",
    "estate_agent",
    "other_sch3_exempt",
)
EXCLUDED_PRODUCTS = (
    "none",
    "immovable_property_s2_4",
    "banking_cap155",
    "sfc_cap571",
    "insurance_cap41",
    "mpf_cap485",
)
CONVICTION_MODES = ("summary", "indictment")

_ALLOWED_KEYS = frozenset(
    {
        "offence_date",
        "conduct_type",
        "exempt_person_category",
        "excluded_product_category",
        "is_telecom_or_broadcasting_licensee",
        "discovery_date",
        "prosecution_date",
        "conviction_mode",
        "undertaking_accepted_s30l",
        "civil_claim_loss_cents",
        "civil_accrual_date",
        "civil_filing_date",
    }
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_cap362_tdo_eval",
        "description": (
            "Cap. 362 Trade Descriptions Ordinance evaluator: 2013-07-19 fair trading "
            "commencement gate (s. 7 goods vs s. 7A services / ss. 13E-13I unfair practices), "
            "Sch. 3 exempt persons (acting in professional capacity; exempt from s. 7A and ss. 13E-13I "
            "only, not s. 7 goods), s. 2(4) immovable property, Sch. 4 financial products "
            "(Cap. 41/155/485/571), s. 16E concurrent jurisdiction routing (OFCA_CA for Cap. 106/562 "
            "licensees directly providing telecom/broadcasting services vs CED), s. 19 dual "
            "prosecution time-bar min(offence+3y, discovery+1y), s. 18 penalty ceilings, "
            "s. 30L/30M/30N undertaking bar flag (SJ-consented, not withdrawn), and s. 36 civil "
            "damages with 2018-12-03 Cap. 338/336 forum limits."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "offence_date": {
                    "type": "string",
                    "description": "Date of alleged offence in strict YYYY-MM-DD (1981-04-01..2099-12-31).",
                },
                "conduct_type": {
                    "type": "string",
                    "enum": list(CONDUCT_TYPES),
                    "description": "Cap. 362 conduct category (s. 7, s. 7A, or ss. 13E-13I).",
                },
                "exempt_person_category": {
                    "type": "string",
                    "enum": list(EXEMPT_PERSONS),
                    "description": (
                        "Schedule 3 exempt professional category acting in professional capacity "
                        "(exempt from s. 7A & ss. 13E-13I only, not s. 7 goods; default 'none')."
                    ),
                },
                "excluded_product_category": {
                    "type": "string",
                    "enum": list(EXCLUDED_PRODUCTS),
                    "description": (
                        "s. 2(4) immovable property ('immovable_property_s2_4') or Schedule 4 "
                        "excluded financial product (Cap. 41/155/485/571; default 'none')."
                    ),
                },
                "is_telecom_or_broadcasting_licensee": {
                    "type": "boolean",
                    "description": (
                        "True when s. 16E applies: Cap. 106/562 licensee practice directly connected "
                        "with providing telecom/broadcasting services (standalone goods go to CED; default false)."
                    ),
                },
                "discovery_date": {
                    "type": "string",
                    "description": "Date prosecutor discovered offence in strict YYYY-MM-DD (>= offence_date).",
                },
                "prosecution_date": {
                    "type": "string",
                    "description": "Date prosecution instituted in strict YYYY-MM-DD (>= offence_date).",
                },
                "conviction_mode": {
                    "type": "string",
                    "enum": list(CONVICTION_MODES),
                    "description": "Trial/conviction mode for s. 18 ceiling (default 'summary').",
                },
                "undertaking_accepted_s30l": {
                    "type": "boolean",
                    "description": (
                        "True if an SJ-consented s. 30L written undertaking was accepted and not "
                        "withdrawn under s. 30N (Part IIIB in force from 2013-07-19; triggers s. 30M bar; default false)."
                    ),
                },
                "civil_claim_loss_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_LOSS_CENTS,
                    "description": "Claimed s. 36 civil loss or damage in HKD cents for forum routing.",
                },
                "civil_accrual_date": {
                    "type": "string",
                    "description": "Date s. 36 cause of action accrued (defaults to offence_date; >= offence_date).",
                },
                "civil_filing_date": {
                    "type": "string",
                    "description": "Date s. 36 civil action filed in strict YYYY-MM-DD (>= civil_accrual_date).",
                },
            },
            "required": ["offence_date", "conduct_type"],
            "additionalProperties": False,
        },
    }
]


def _strict_iso_date(raw: Any, field: str) -> dt.date:
    if not isinstance(raw, str) or raw != raw.strip() or len(raw) != 10:
        raise ValueError(f"Field {field!r} must be strict YYYY-MM-DD without surrounding whitespace.")
    parsed = req_iso_date(raw, field)
    if parsed < ORDINANCE_FROM or parsed > LAST_ALLOWED_DATE:
        raise ValueError(f"Field {field!r} must be within 1981-04-01..2099-12-31.")
    return parsed


def _add_years(d: dt.date, years: int) -> dt.date:
    target_year = d.year + years
    last_day = calendar.monthrange(target_year, d.month)[1]
    return dt.date(target_year, d.month, min(d.day, last_day))


def eval_cap362_tdo(
    *,
    offence_date: str,
    conduct_type: str,
    exempt_person_category: str = "none",
    excluded_product_category: str = "none",
    is_telecom_or_broadcasting_licensee: bool = False,
    discovery_date: str | None = None,
    prosecution_date: str | None = None,
    conviction_mode: str = "summary",
    undertaking_accepted_s30l: bool = False,
    civil_claim_loss_cents: int | None = None,
    civil_accrual_date: str | None = None,
    civil_filing_date: str | None = None,
) -> dict[str, Any]:
    """Evaluate Cap. 362 Trade Descriptions Ordinance scope, limits, penalties, and s. 36 remedy."""
    off_d = _strict_iso_date(offence_date, "offence_date")
    checked_conduct = req_enum({"conduct_type": conduct_type}, "conduct_type", CONDUCT_TYPES)
    checked_exempt = req_enum(
        {"exempt_person_category": exempt_person_category},
        "exempt_person_category",
        EXEMPT_PERSONS,
    )
    checked_excluded = req_enum(
        {"excluded_product_category": excluded_product_category},
        "excluded_product_category",
        EXCLUDED_PRODUCTS,
    )
    checked_telecom = req_bool(
        {"is_telecom_or_broadcasting_licensee": is_telecom_or_broadcasting_licensee},
        "is_telecom_or_broadcasting_licensee",
        default=False,
    )
    checked_conv = req_enum({"conviction_mode": conviction_mode}, "conviction_mode", CONVICTION_MODES)
    checked_s30l = req_bool(
        {"undertaking_accepted_s30l": undertaking_accepted_s30l},
        "undertaking_accepted_s30l",
        default=False,
    )

    disc_d: dt.date | None = None
    if discovery_date is not None:
        disc_d = _strict_iso_date(discovery_date, "discovery_date")
        if disc_d < off_d:
            raise ValueError("discovery_date cannot precede offence_date.")

    pros_d: dt.date | None = None
    if prosecution_date is not None:
        pros_d = _strict_iso_date(prosecution_date, "prosecution_date")
        if pros_d < off_d:
            raise ValueError("prosecution_date cannot precede offence_date.")

    loss_cents: int | None = None
    if civil_claim_loss_cents is not None:
        loss_cents = req_int(
            {"civil_claim_loss_cents": civil_claim_loss_cents},
            "civil_claim_loss_cents",
            min_val=0,
            max_val=MAX_LOSS_CENTS,
        )

    accrual_d: dt.date = off_d
    if civil_accrual_date is not None:
        accrual_d = _strict_iso_date(civil_accrual_date, "civil_accrual_date")
        if accrual_d < off_d:
            raise ValueError("civil_accrual_date cannot precede offence_date.")

    filing_d: dt.date | None = None
    if civil_filing_date is not None:
        filing_d = _strict_iso_date(civil_filing_date, "civil_filing_date")
        if filing_d < accrual_d:
            raise ValueError("civil_filing_date cannot precede civil_accrual_date.")

    facts = load_fact_json(FACT_FILE)
    ordinance_from = dt.date.fromisoformat(facts["ordinance_commencement_date"])
    fair_trading_cutoff = dt.date.fromisoformat(facts["fair_trading_amendment_commencement_date"])
    civil_forum_2018_cutoff = dt.date.fromisoformat(facts["civil_forum_2018_revision_date"])
    conduct_types = tuple(facts["conduct_types"])
    sch3_categories = tuple(facts["sch3_exempt_person_categories"])
    s2_4_categories = tuple(facts["s2_4_excluded_immovable_property"])
    sch4_categories = tuple(facts["sch4_excluded_product_categories"])
    reg_ced, reg_ofca = tuple(facts["enforcement_regulators"])

    if off_d < ordinance_from:
        raise ValueError(f"offence_date cannot precede {ordinance_from.isoformat()}.")
    if checked_conduct not in conduct_types:
        raise ValueError(f"Unsupported conduct_type: {checked_conduct!r}")
    if checked_exempt != "none" and checked_exempt not in sch3_categories:
        raise ValueError(f"Unsupported exempt_person_category: {checked_exempt!r}")
    if checked_excluded != "none" and checked_excluded not in (*s2_4_categories, *sch4_categories):
        raise ValueError(f"Unsupported excluded_product_category: {checked_excluded!r}")

    indict_fine = int(facts["s18_indictment_max_fine_cents"])
    indict_months = int(facts["s18_indictment_max_imprisonment_months"])
    summ_fine = int(facts["s18_summary_max_fine_cents"])
    summ_months = int(facts["s18_summary_max_imprisonment_months"])
    off_years = int(facts["s19_prosecution_limit_from_offence_years"])
    disc_years = int(facts["s19_prosecution_limit_from_discovery_years"])
    s36_years = int(facts["s36_civil_limitation_years"])
    pre2018_sct_max = int(facts["civil_forum_pre_2018_sct_max_cents"])
    pre2018_dc_max = int(facts["civil_forum_pre_2018_dc_max_cents"])
    sct_max = int(facts["civil_forum_sct_max_cents"])
    dc_max = int(facts["civil_forum_dc_max_cents"])

    fair_trading_in_force = off_d >= fair_trading_cutoff
    conduct_in_force = fair_trading_in_force or (checked_conduct == "false_td_goods")

    if checked_exempt in sch3_categories and checked_conduct != "false_td_goods":
        exclusion_reason: str | None = f"sch3_exempt_person:{checked_exempt}"
    elif checked_excluded in s2_4_categories:
        exclusion_reason = "s2_4_immovable_property"
    elif checked_excluded in sch4_categories:
        exclusion_reason = f"sch4_excluded_product:{checked_excluded}"
    elif not conduct_in_force:
        exclusion_reason = "pre_2013_07_19_commencement"
    else:
        exclusion_reason = None
    in_tdo_scope = exclusion_reason is None

    # s. 16E concurrent jurisdiction covers in-scope non-goods practices directly connected with
    # providing Cap. 106/562 telecom/broadcasting services; standalone goods and excluded items route to CED.
    regulator = (
        reg_ofca
        if (checked_telecom and in_tdo_scope and checked_conduct != "false_td_goods")
        else reg_ced
    )

    off_deadline = _add_years(off_d, off_years)
    disc_deadline: dt.date | None = _add_years(disc_d, disc_years) if disc_d is not None else None
    if disc_deadline is None:
        pros_deadline = off_deadline
        binding_arm = "offence_3yr"
    elif disc_deadline < off_deadline:
        pros_deadline = disc_deadline
        binding_arm = "discovery_1yr"
    elif off_deadline < disc_deadline:
        pros_deadline = off_deadline
        binding_arm = "offence_3yr"
    else:
        pros_deadline = off_deadline
        binding_arm = "tie"

    pros_barred: bool | None = (pros_d > pros_deadline) if pros_d is not None else None

    if not in_tdo_scope:
        max_fine = 0
        max_months = 0
    elif checked_conv == "indictment":
        max_fine = indict_fine
        max_months = indict_months
    else:
        max_fine = summ_fine
        max_months = summ_months

    s36_available = fair_trading_in_force and in_tdo_scope
    civ_deadline: dt.date | None = _add_years(accrual_d, s36_years) if s36_available else None
    civ_barred: bool | None = (
        (filing_d > civ_deadline) if (civ_deadline is not None and filing_d is not None) else None
    )

    civil_forum_hint: str | None = None
    if s36_available and loss_cents is not None:
        forum_date = filing_d if filing_d is not None else accrual_d
        if forum_date < civil_forum_2018_cutoff:
            sct_limit, dc_limit = pre2018_sct_max, pre2018_dc_max
        else:
            sct_limit, dc_limit = sct_max, dc_max
        if loss_cents <= sct_limit:
            civil_forum_hint = "SCT"
        elif loss_cents <= dc_limit:
            civil_forum_hint = "DC"
        else:
            civil_forum_hint = "CFI"

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "offence_date": off_d.isoformat(),
        "conduct_type": checked_conduct,
        "section_cite": SECTION_CITES[checked_conduct],
        "fair_trading_regime_in_force": fair_trading_in_force,
        "conduct_in_force": conduct_in_force,
        "exempt_person_category": checked_exempt,
        "excluded_product_category": checked_excluded,
        "in_tdo_scope": in_tdo_scope,
        "exclusion_reason": exclusion_reason,
        "is_telecom_or_broadcasting_licensee": checked_telecom,
        "regulator": regulator,
        "discovery_date": disc_d.isoformat() if disc_d is not None else None,
        "prosecution_date": pros_d.isoformat() if pros_d is not None else None,
        "s19_offence_arm_deadline": off_deadline.isoformat(),
        "s19_discovery_arm_deadline": disc_deadline.isoformat() if disc_deadline is not None else None,
        "s19_prosecution_deadline": pros_deadline.isoformat(),
        "s19_binding_limitation_arm": binding_arm,
        "prosecution_time_barred": pros_barred,
        "conviction_mode": checked_conv,
        "s18_max_fine_cents": max_fine,
        "s18_max_imprisonment_months": max_months,
        "s30l_civil_undertaking_accepted": checked_s30l,
        "s30l_precludes_prosecution": fair_trading_in_force and in_tdo_scope and checked_s30l,
        "s36_available": s36_available,
        "contracting_out_void": s36_available,
        "civil_accrual_date": accrual_d.isoformat(),
        "s36_civil_limitation_deadline": civ_deadline.isoformat() if civ_deadline is not None else None,
        "civil_time_barred": civ_barred,
        "civil_forum_hint": civil_forum_hint,
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


def handle_hk_cap362_tdo_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    unknown = sorted(set(arguments) - _ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown argument(s): {', '.join(unknown)}")
    for fname in _ALLOWED_KEYS:
        if fname in arguments and arguments[fname] is None:
            raise ValueError(f"Field {fname!r} cannot be null.")
    if "offence_date" not in arguments:
        raise ValueError("Missing required field: offence_date")
    if "conduct_type" not in arguments:
        raise ValueError("Missing required field: conduct_type")

    off_iso = _strict_iso_date(arguments["offence_date"], "offence_date").isoformat()
    conduct_type = req_enum(arguments, "conduct_type", CONDUCT_TYPES)
    exempt_person = req_enum(arguments, "exempt_person_category", EXEMPT_PERSONS, default="none")
    excluded_product = req_enum(arguments, "excluded_product_category", EXCLUDED_PRODUCTS, default="none")
    is_telecom = req_bool(arguments, "is_telecom_or_broadcasting_licensee", default=False)
    disc_iso = (
        _strict_iso_date(arguments["discovery_date"], "discovery_date").isoformat()
        if "discovery_date" in arguments
        else None
    )
    pros_iso = (
        _strict_iso_date(arguments["prosecution_date"], "prosecution_date").isoformat()
        if "prosecution_date" in arguments
        else None
    )
    conv_mode = req_enum(arguments, "conviction_mode", CONVICTION_MODES, default="summary")
    s30l = req_bool(arguments, "undertaking_accepted_s30l", default=False)
    loss_cents = (
        req_int(arguments, "civil_claim_loss_cents", min_val=0, max_val=MAX_LOSS_CENTS)
        if "civil_claim_loss_cents" in arguments
        else None
    )
    accrual_iso = (
        _strict_iso_date(arguments["civil_accrual_date"], "civil_accrual_date").isoformat()
        if "civil_accrual_date" in arguments
        else None
    )
    filing_iso = (
        _strict_iso_date(arguments["civil_filing_date"], "civil_filing_date").isoformat()
        if "civil_filing_date" in arguments
        else None
    )
    return eval_cap362_tdo(
        offence_date=off_iso,
        conduct_type=conduct_type,
        exempt_person_category=exempt_person,
        excluded_product_category=excluded_product,
        is_telecom_or_broadcasting_licensee=is_telecom,
        discovery_date=disc_iso,
        prosecution_date=pros_iso,
        conviction_mode=conv_mode,
        undertaking_accepted_s30l=s30l,
        civil_claim_loss_cents=loss_cents,
        civil_accrual_date=accrual_iso,
        civil_filing_date=filing_iso,
    )


HANDLERS = {"hk_cap362_tdo_eval": handle_hk_cap362_tdo_eval}
