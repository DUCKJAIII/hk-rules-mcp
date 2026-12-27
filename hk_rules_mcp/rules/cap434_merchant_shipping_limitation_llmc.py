from __future__ import annotations

from hk_rules_mcp.rules import (
    fact_pin_for,
    load_fact_json,
    req_bool,
    req_enum,
    req_int,
    req_iso_date,
)

PACK = "statutes"
RULE_ID = "cap434.merchant_shipping_limitation_llmc"
STATUTORY_CUTOFFS = {"cap434_amended_llmc_limits": "2017-12-04"}
LEAN_THEOREMS = (
    "HKRules.Rules.Cap434.MerchantShippingLlmc.evalLlmc_ok_iff",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_personal_cap_eq_two_mul_other",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.prior_personal_cap_eq_two_mul_other",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_personal_cap_monotone",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_other_cap_monotone",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.passenger_cap_formula",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.amended_regime_from_cutoff",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.prior_regime_before_cutoff",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.salvor_deemed_tonnage",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.conduct_barring_blocks_limitation",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.other_person_no_limitation",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.claim_within_cap_iff",
    "HKRules.Rules.Cap434.MerchantShippingLlmc.excess_eq_claim_sub_cap",
)
FACT_FILE = "facts/cap434_merchant_shipping_limitation_llmc.json"
_FACTS = load_fact_json(FACT_FILE)
_RATES = {
    (True, "personal_injury_death"): (_FACTS["amended_personal_base_sdr"], _FACTS["amended_personal_band2_rate_sdr"], _FACTS["amended_personal_band3_rate_sdr"], _FACTS["amended_personal_band4_rate_sdr"]),
    (True, "other_claims"): (_FACTS["amended_other_base_sdr"], _FACTS["amended_other_band2_rate_sdr"], _FACTS["amended_other_band3_rate_sdr"], _FACTS["amended_other_band4_rate_sdr"]),
    (False, "personal_injury_death"): (_FACTS["prior_personal_base_sdr"], _FACTS["prior_personal_band2_rate_sdr"], _FACTS["prior_personal_band3_rate_sdr"], _FACTS["prior_personal_band4_rate_sdr"]),
    (False, "other_claims"): (_FACTS["prior_other_base_sdr"], _FACTS["prior_other_band2_rate_sdr"], _FACTS["prior_other_band3_rate_sdr"], _FACTS["prior_other_band4_rate_sdr"]),
}
_ALLOWED_KEYS = {
    "incident_date",
    "gross_tonnage",
    "claim_type",
    "claim_amount_milli_sdr",
    "person_type",
    "salvor_deemed_tonnage_applies",
    "passenger_capacity",
    "personal_act_or_omission",
    "intent_to_cause_loss",
    "reckless_with_knowledge_loss_probable",
}


def _strict_enum(args, name, choices):
    value = args.get(name)
    if isinstance(value, str) and value != value.strip():
        raise ValueError(f"{name} must not contain surrounding whitespace")
    return req_enum(args, name, choices)


def _band_cap(tonnage, base, rate2, rate3, rate4):
    band2 = min(max(tonnage - _FACTS["base_tonnage"], 0), _FACTS["band2_upper_tonnage"] - _FACTS["base_tonnage"])
    band3 = min(max(tonnage - _FACTS["band2_upper_tonnage"], 0), _FACTS["band3_upper_tonnage"] - _FACTS["band2_upper_tonnage"])
    band4 = max(tonnage - _FACTS["band3_upper_tonnage"], 0)
    return base + band2 * rate2 + band3 * rate3 + band4 * rate4


def _handler(args):
    if not isinstance(args, dict):
        raise ValueError("args must be an object")
    unknown = sorted(set(args) - _ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"unknown argument: {unknown[0]}")
    raw_date = args.get("incident_date")
    if isinstance(raw_date, str) and raw_date != raw_date.strip():
        raise ValueError("incident_date must not contain surrounding whitespace")
    incident_date = req_iso_date(raw_date, "incident_date")
    gross_tonnage = req_int(args, "gross_tonnage", min_val=0, max_val=10000000)
    claim_type = _strict_enum(args, "claim_type", ("personal_injury_death", "other_claims", "passenger_claims"))
    claim_amount_milli_sdr = req_int(args, "claim_amount_milli_sdr", min_val=0, max_val=1000000000000000)
    person_type = _strict_enum(args, "person_type", ("shipowner", "salvor", "other"))
    salvor_deemed = req_bool(args, "salvor_deemed_tonnage_applies", default=False)
    passenger_capacity = req_int(args, "passenger_capacity", min_val=0, max_val=1000000, default=0)
    personal_act = req_bool(args, "personal_act_or_omission", default=False)
    intent = req_bool(args, "intent_to_cause_loss", default=False)
    reckless = req_bool(args, "reckless_with_knowledge_loss_probable", default=False)
    amended = incident_date.isoformat() >= _FACTS["amended_limits_effective_date"]
    deemed_applies = salvor_deemed and person_type == "salvor" and claim_type != "passenger_claims"
    effective_tonnage = _FACTS["salvor_deemed_tonnage"] if deemed_applies else gross_tonnage
    if claim_type == "passenger_claims":
        cap_sdr = passenger_capacity * _FACTS["passenger_per_person_sdr"]
    else:
        cap_sdr = _band_cap(effective_tonnage, *_RATES[(amended, claim_type)])
    cap_milli_sdr = cap_sdr * _FACTS["sdr_scale"]
    conduct_barring = personal_act and (intent or reckless)
    limitation_available = person_type in ("shipowner", "salvor") and not conduct_barring
    return {
        "ok": True,
        "rule_id": RULE_ID,
        "rule_ref": _FACTS["rule_ref"],
        "ordinance_chapter": _FACTS["ordinance_chapter"],
        "incident_date": incident_date.isoformat(),
        "amended_limits_apply": amended,
        "claim_type": claim_type,
        "person_type": person_type,
        "gross_tonnage": gross_tonnage,
        "effective_tonnage": effective_tonnage,
        "conduct_barring_limitation": conduct_barring,
        "limitation_available": limitation_available,
        "cap_sdr": cap_sdr,
        "cap_milli_sdr": cap_milli_sdr,
        "claim_amount_milli_sdr": claim_amount_milli_sdr,
        "claim_within_cap": claim_amount_milli_sdr <= cap_milli_sdr,
        "excess_milli_sdr": max(claim_amount_milli_sdr - cap_milli_sdr, 0),
        "verification_tier": "tier3_lean4_proved",
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
    }


TOOLS = [
    {
        "name": "hk_cap434_merchant_shipping_limitation_llmc_eval",
        "title": "Cap. 434 LLMC tonnage band SDR limitation caps",
        "description": "Exact integer SDR limitation caps under Cap. 434 Sch. 2 Arts. 4, 6 and 7, including the amended limits from 2017-12-04 and the conduct barring limitation gate.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["incident_date", "gross_tonnage", "claim_type", "claim_amount_milli_sdr", "person_type"],
            "properties": {
                "incident_date": {"type": "string", "format": "date"},
                "gross_tonnage": {"type": "integer", "minimum": 0, "maximum": 10000000},
                "claim_type": {"type": "string", "enum": ["personal_injury_death", "other_claims", "passenger_claims"]},
                "claim_amount_milli_sdr": {"type": "integer", "minimum": 0, "maximum": 1000000000000000},
                "person_type": {"type": "string", "enum": ["shipowner", "salvor", "other"]},
                "salvor_deemed_tonnage_applies": {"type": "boolean", "default": False},
                "passenger_capacity": {"type": "integer", "minimum": 0, "maximum": 1000000, "default": 0},
                "personal_act_or_omission": {"type": "boolean", "default": False},
                "intent_to_cause_loss": {"type": "boolean", "default": False},
                "reckless_with_knowledge_loss_probable": {"type": "boolean", "default": False},
            },
        },
    },
]

HANDLERS = {"hk_cap434_merchant_shipping_limitation_llmc_eval": _handler}
