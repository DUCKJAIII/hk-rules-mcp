"""HK + US Banking AML & Sanctions Compliance Corridor (?packs=securities)."""

from __future__ import annotations

import copy
import datetime as dt
from typing import Any

from server.rules import (
    fact_pin_for,
    load_fact_json,
    req_bool,
    req_enum,
    req_int,
    req_iso_date,
)
from server.rules.cap615_amlo_cdd_gates import (
    FACT_FILE as _HK_CAP615_FACT_FILE,
    TOOLS as _HK_CAP615_TOOLS,
    handle_hk_cap615_amlo_eval,
)

PACK = "securities"
FACT_FILE = "facts/corridor_hk_us_aml.json"
RULE_ID = "corridor.hk_us.aml_and_sanctions"
VERIFICATION_TIER = "tier2_boundary_swept"

STATUTORY_CUTOFFS: dict[str, str] = {
    "us_ofac_10yr_recordkeeping_501_601": "2025-03-12",
    "us_fincen_cta_boi_foreign_only_ifr": "2025-03-21",
    "us_fincen_cta_boi_foreign_only_final": "2026-08-14",
}

BPS_DENOMINATOR = 10_000
MAX_HOLDERS = 32
MAX_SAFE_CENTS = 10**15
MIN_DATE = dt.date(2018, 3, 1)

US_OVERLAYS = ("enacted_only", "fincen_cdd_20261119_nprm_preview")
FORMATION_JURISDICTIONS = ("HK", "US", "OTHER_NON_US")
SUBMITTED_ID_TYPES = ("passport", "hkid", "ssn", "itin", "other_gov_id")

ALLOWED_TOP_KEYS: frozenset[str] = frozenset({"hk", "us"})
ALLOWED_US_KEYS: frozenset[str] = frozenset(
    {
        "assessment_date",
        "us_regulatory_overlay",
        "has_usd_clearing_or_us_nexus",
        "entity_formation_jurisdiction",
        "registered_to_do_business_in_us_state",
        "non_us_ubo_bps",
        "us_person_ubo_bps",
        "ofac_non_un_sdn_holdings_bps",
        "un_gazetted_holdings_bps",
        "ofac_sdn_controls_entity",
        "usd_amount_cents",
        "submitted_id_type",
        "is_repeat_subaccount_opening",
    }
)

_HK_INPUT_SCHEMA = copy.deepcopy(_HK_CAP615_TOOLS[0]["inputSchema"])

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_corridor_aml_sanctions_eval",
        "description": (
            "Evaluates cross-border Hong Kong and United States banking AML, CDD, CTA BOI, Travel Rule, "
            "and sanctions obligations on USD-clearing accounts and wires. Delegates the Hong Kong leg "
            "directly to Cap. 615 (`hk_cap615_amlo_eval`) and reconciles US FinCEN `31 CFR 1010.230` "
            "(>=2,500 bps inclusive equity UBO + 1 mandatory control person vs HK strict >2,500 bps), "
            "OFAC `31 CFR 501.601` 10-year recordkeeping (effective 2025-03-12 vs HK 5-year AMLO floor), "
            "FinCEN CTA BOI foreign-only 30-day reporting (effective 2025-03-21 / 2026-08-14, excluding "
            "US-person beneficial owners), OFAC 50% Rule (>=5,000 bps aggregate SDN blocking vs HK "
            "UN-only Cap. 537 / 575 freezes), HK$8,000 vs US$3,000 Travel Rule floors, and opt-in "
            "FinCEN 2026-11-19 CDD NPRM preview."
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "hk": _HK_INPUT_SCHEMA,
                "us": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "assessment_date": {
                            "type": "string",
                            "description": "US assessment date in YYYY-MM-DD format (>= 2018-03-01).",
                        },
                        "us_regulatory_overlay": {
                            "type": "string",
                            "enum": list(US_OVERLAYS),
                            "default": "enacted_only",
                        },
                        "has_usd_clearing_or_us_nexus": {
                            "type": "boolean",
                            "default": True,
                        },
                        "entity_formation_jurisdiction": {
                            "type": "string",
                            "enum": list(FORMATION_JURISDICTIONS),
                            "default": "HK",
                        },
                        "registered_to_do_business_in_us_state": {
                            "type": "boolean",
                            "default": False,
                        },
                        "non_us_ubo_bps": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": BPS_DENOMINATOR},
                            "maxItems": MAX_HOLDERS,
                            "default": [],
                        },
                        "us_person_ubo_bps": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": BPS_DENOMINATOR},
                            "maxItems": MAX_HOLDERS,
                            "default": [],
                        },
                        "ofac_non_un_sdn_holdings_bps": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": BPS_DENOMINATOR},
                            "maxItems": MAX_HOLDERS,
                            "default": [],
                        },
                        "un_gazetted_holdings_bps": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": BPS_DENOMINATOR},
                            "maxItems": MAX_HOLDERS,
                            "default": [],
                        },
                        "ofac_sdn_controls_entity": {
                            "type": "boolean",
                            "default": False,
                        },
                        "usd_amount_cents": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": MAX_SAFE_CENTS,
                            "default": 0,
                        },
                        "submitted_id_type": {
                            "type": "string",
                            "enum": list(SUBMITTED_ID_TYPES),
                            "default": "passport",
                        },
                        "is_repeat_subaccount_opening": {
                            "type": "boolean",
                            "default": False,
                        },
                    },
                    "required": ["assessment_date"],
                },
            },
            "required": ["hk", "us"],
        },
    }
]


def _req_bps_array(obj: dict[str, Any], key: str) -> list[int]:
    raw = obj.get(key, [])
    if not isinstance(raw, list):
        raise ValueError(f"Field 'us.{key}' must be an array of integers.")
    if len(raw) > MAX_HOLDERS:
        raise ValueError(f"Field 'us.{key}' exceeds maxItems={MAX_HOLDERS}.")
    out: list[int] = []
    for idx, val in enumerate(raw):
        if isinstance(val, bool) or not isinstance(val, int):
            raise ValueError(f"Field 'us.{key}[{idx}]' must be an exact integer.")
        if val < 0 or val > BPS_DENOMINATOR:
            raise ValueError(f"Field 'us.{key}[{idx}]' must be in 0..{BPS_DENOMINATOR}.")
        out.append(val)
    if sum(out) > BPS_DENOMINATOR:
        raise ValueError(f"Sum of 'us.{key}' cannot exceed {BPS_DENOMINATOR} bps.")
    return out


def handle_hk_corridor_aml_sanctions_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")
    unknown_top = sorted(set(arguments.keys()) - ALLOWED_TOP_KEYS)
    if unknown_top:
        raise ValueError(f"Unknown top-level field(s) for hk_corridor_aml_sanctions_eval: {', '.join(unknown_top)}")

    hk_args = arguments.get("hk")
    us_args = arguments.get("us")
    if not isinstance(hk_args, dict):
        raise ValueError("Field 'hk' must be a JSON object.")
    if not isinstance(us_args, dict):
        raise ValueError("Field 'us' must be a JSON object.")

    unknown_us = sorted(set(us_args.keys()) - ALLOWED_US_KEYS)
    if unknown_us:
        raise ValueError(f"Unknown field(s) in 'us': {', '.join(unknown_us)}")

    hk_res = handle_hk_cap615_amlo_eval(hk_args)
    facts = load_fact_json(FACT_FILE)

    us_ubo_inc_bps = int(facts["us_fincen_cdd_inclusive_ubo_bps"])
    us_ctrl_cnt = int(facts["us_fincen_cdd_mandatory_control_persons"])
    ofac_ret_cutoff = dt.date.fromisoformat(str(facts["us_ofac_retention_cutoff_date"]))
    ofac_pre_ret = int(facts["us_ofac_pre_20250312_retention_years"])
    ofac_post_ret = int(facts["us_ofac_post_20250312_retention_years"])
    cta_launch_dt = dt.date.fromisoformat(str(facts["us_cta_boi_launch_date"]))
    cta_ifr_dt = dt.date.fromisoformat(str(facts["us_cta_boi_foreign_only_ifr_date"]))
    cta_2024_days = int(facts["us_cta_boi_2024_initial_filing_days"])
    cta_std_days = int(facts["us_cta_boi_standard_filing_days"])
    ofac_50pct_bps = int(facts["us_ofac_50pct_rule_aggregate_bps"])
    hk_un_freeze_bps = int(facts["hk_un_freeze_ownership_bps"])
    us_travel_floor_cents = int(facts["us_bsa_travel_rule_floor_usd_cents"])
    nprm_dt = dt.date.fromisoformat(str(facts["fincen_cdd_nprm_2026_date"]))

    us_dt = req_iso_date(us_args.get("assessment_date"), "us.assessment_date")
    if us_dt < MIN_DATE:
        raise ValueError("Field 'us.assessment_date' must be >= 2018-03-01.")

    us_overlay = req_enum(us_args, "us_regulatory_overlay", US_OVERLAYS, default="enacted_only")
    if us_overlay == "fincen_cdd_20261119_nprm_preview" and us_dt < nprm_dt:
        raise ValueError(
            "us_regulatory_overlay 'fincen_cdd_20261119_nprm_preview' requires us.assessment_date >= 2026-11-19."
        )

    has_us_nexus = req_bool(us_args, "has_usd_clearing_or_us_nexus", default=True)
    formation = req_enum(us_args, "entity_formation_jurisdiction", FORMATION_JURISDICTIONS, default="HK")
    us_state_reg = req_bool(us_args, "registered_to_do_business_in_us_state", default=False)

    non_us_ubos = _req_bps_array(us_args, "non_us_ubo_bps")
    us_person_ubos = _req_bps_array(us_args, "us_person_ubo_bps")
    if sum(non_us_ubos) + sum(us_person_ubos) > BPS_DENOMINATOR:
        raise ValueError("Combined sum of 'us.non_us_ubo_bps' and 'us.us_person_ubo_bps' cannot exceed 10000 bps.")

    ofac_non_un_bps = _req_bps_array(us_args, "ofac_non_un_sdn_holdings_bps")
    un_gazetted_bps = _req_bps_array(us_args, "un_gazetted_holdings_bps")
    if sum(ofac_non_un_bps) + sum(un_gazetted_bps) > BPS_DENOMINATOR:
        raise ValueError(
            "Combined sum of 'us.ofac_non_un_sdn_holdings_bps' and 'us.un_gazetted_holdings_bps' cannot exceed 10000 bps."
        )

    sdn_controls = req_bool(us_args, "ofac_sdn_controls_entity", default=False)
    usd_cents = req_int(us_args, "usd_amount_cents", default=0, min_val=0, max_val=MAX_SAFE_CENTS)
    id_type = req_enum(us_args, "submitted_id_type", SUBMITTED_ID_TYPES, default="passport")
    is_repeat_sub = req_bool(us_args, "is_repeat_subaccount_opening", default=False)

    is_individual = hk_res["customer_type"] == "individual"
    hk_eq_ubos = int(hk_res["ubo_equity_qualifying_count"])

    if is_individual or not has_us_nexus:
        us_eq_ubos = 0
        us_ctrl_ubos = 0
    else:
        us_eq_ubos = sum(1 for b in (non_us_ubos + us_person_ubos) if b >= us_ubo_inc_bps)
        us_ctrl_ubos = us_ctrl_cnt
    delta_eq_ubos = us_eq_ubos - hk_eq_ubos

    hk_ret_years = int(hk_res["min_record_retention_years"])
    if has_us_nexus:
        us_ofac_ret_years = ofac_post_ret if us_dt >= ofac_ret_cutoff else ofac_pre_ret
    else:
        us_ofac_ret_years = 0
    reconciled_ret_years = us_ofac_ret_years if us_ofac_ret_years >= hk_ret_years else hk_ret_years
    ret_gap_years = reconciled_ret_years - hk_ret_years

    if is_individual or us_dt < cta_launch_dt:
        cta_req = False
        cta_days = 0
        cta_reportable_cnt = 0
    elif us_dt >= cta_ifr_dt:
        if formation != "US" and us_state_reg:
            cta_req = True
            cta_days = cta_std_days
            cta_reportable_cnt = sum(1 for b in non_us_ubos if b >= us_ubo_inc_bps)
        else:
            cta_req = False
            cta_days = 0
            cta_reportable_cnt = 0
    else:
        if formation == "US" or us_state_reg:
            cta_req = True
            cta_days = cta_2024_days if us_dt.year == 2024 else cta_std_days
            cta_reportable_cnt = sum(1 for b in (non_us_ubos + us_person_ubos) if b >= us_ubo_inc_bps)
        else:
            cta_req = False
            cta_days = 0
            cta_reportable_cnt = 0

    agg_un_bps = sum(un_gazetted_bps)
    agg_ofac_bps = sum(ofac_non_un_bps) + agg_un_bps
    hk_un_freeze = agg_un_bps >= hk_un_freeze_bps
    us_ofac_blocked = (agg_ofac_bps >= ofac_50pct_bps) or sdn_controls
    usd_prohibited = has_us_nexus and us_ofac_blocked

    hk_travel = bool(hk_res["travel_rule_triggered"])
    us_travel = (
        has_us_nexus
        and (hk_args.get("transaction_kind", "account_relationship") in ("wire_transfer", "va_transfer"))
        and (usd_cents >= us_travel_floor_cents)
    )
    reconciled_travel = hk_travel or us_travel

    if us_overlay == "fincen_cdd_20261119_nprm_preview":
        us_repeat_bo_req = (not is_repeat_sub) and has_us_nexus and (not is_individual)
        us_id_valid = id_type != "itin"
    else:
        us_repeat_bo_req = has_us_nexus and (not is_individual)
        us_id_valid = True

    us_regime = "us_ofac_10y_cta_foreign_only" if us_dt >= cta_ifr_dt else (
        "us_ofac_10y_pre_cta_ifr" if us_dt >= ofac_ret_cutoff else "us_ofac_5y_legacy"
    )
    if us_overlay != "enacted_only":
        us_regime = f"{us_regime}+{us_overlay}"

    return {
        "ok": True,
        "rule_id": RULE_ID,
        "verification_tier": VERIFICATION_TIER,
        "lean_theorems": [],
        "regime_applied": f"{hk_res['regime_applied']}|{us_regime}",
        "hk_equity_ubo_count": hk_eq_ubos,
        "us_fincen_equity_ubo_count": us_eq_ubos,
        "us_fincen_control_person_count": us_ctrl_ubos,
        "delta_equity_ubo_count": delta_eq_ubos,
        "hk_retention_years": hk_ret_years,
        "us_ofac_retention_years": us_ofac_ret_years,
        "reconciled_retention_years": reconciled_ret_years,
        "retention_gap_years": ret_gap_years,
        "us_cta_boi_filing_required": cta_req,
        "us_cta_boi_deadline_days": cta_days,
        "us_cta_reportable_beneficial_owner_count": cta_reportable_cnt,
        "aggregate_un_gazetted_bps": agg_un_bps,
        "aggregate_ofac_sdn_bps": agg_ofac_bps,
        "hk_domestic_un_freeze_triggered": hk_un_freeze,
        "us_ofac_blocked_by_50pct_rule": us_ofac_blocked,
        "usd_correspondent_prohibited": usd_prohibited,
        "hk_travel_rule_triggered": hk_travel,
        "us_travel_rule_triggered": us_travel,
        "reconciled_travel_rule_required": reconciled_travel,
        "us_repeat_account_bo_cert_required": us_repeat_bo_req,
        "us_submitted_owner_id_valid": us_id_valid,
        "reconciled_material_trigger_refresh_required": True,
        "hk_domestic_receipt": hk_res,
        "fact_provenance": [fact_pin_for(FACT_FILE), fact_pin_for(_HK_CAP615_FACT_FILE)],
    }


HANDLERS = {"hk_corridor_aml_sanctions_eval": handle_hk_corridor_aml_sanctions_eval}
