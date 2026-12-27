from __future__ import annotations

from hk_rules_mcp.rules import (
    RulePlugin,
    load_facts,
    req_bool,
    req_enum,
    req_int,
    req_iso_date,
)

PACK = "statutes"
RULE_ID = "cap434.merchant_shipping_limitation_llmc"
STATUTORY_CUTOFFS = {"cap434_amended_llmc_limits": "2017-12-04"}

_FACTS = load_facts("cap434_merchant_shipping_limitation_llmc")
_RATES = {
    (True, "personal_injury_death"): (_FACTS["amended_personal_base_sdr"], _FACTS["amended_personal_band2_rate_sdr"], _FACTS["amended_personal_band3_rate_sdr"], _FACTS["amended_personal_band4_rate_sdr"]),
    (True, "other_claims"): (_FACTS["amended_other_base_sdr"], _FACTS["amended_other_band2_rate_sdr"], _FACTS["amended_other_band3_rate_sdr"], _FACTS["amended_other_band4_rate_sdr"]),
    (False, "personal_injury_death"): (_FACTS["prior_personal_base_sdr"], _FACTS["prior_personal_band2_rate_sdr"], _FACTS["prior_personal_band3_rate_sdr"], _FACTS["prior_personal_band4_rate_sdr"]),
    (False, "other_claims"): (_FACTS["prior_other_base_sdr"], _FACTS["prior_other_band2_rate_sdr"], _FACTS["prior_other_band3_rate_sdr"], _FACTS["prior_other_band4_rate_sdr"]),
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
    incident_date = req_iso_date(args, "incident_date")
    gross_tonnage = req_int(args, "gross_tonnage", minimum=0)
    claim_type = _strict_enum(args, "claim_type", ("personal_injury_death", "other_claims", "passenger_claims"))
    claim_amount_milli_sdr = req_int(args, "claim_amount_milli_sdr", minimum=0)
    person_type = _strict_enum(args, "person_type", ("shipowner", "salvor", "other"))
    salvor_deemed = req_bool(args, "salvor_deemed_tonnage_applies")
    passenger_capacity = req_int(args, "passenger_capacity", minimum=0)
    personal_act = req_bool(args, "personal_act_or_omission")
    intent = req_bool(args, "intent_to_cause_loss")
    reckless = req_bool(args, "reckless_with_knowledge_loss_probable")
    amended = incident_date >= _FACTS["amended_limits_effective_date"]
    effective_tonnage = _FACTS["salvor_deemed_tonnage"] if salvor_deemed else gross_tonnage
    if claim_type == "passenger_claims":
        cap_sdr = passenger_capacity * _FACTS["passenger_per_person_sdr"]
    else:
        cap_sdr = _band_cap(effective_tonnage, *_RATES[(amended, claim_type)])
    cap_milli_sdr = cap_sdr * _FACTS["sdr_scale"]
    conduct_barring = personal_act and (intent or reckless)
    limitation_available = person_type in ("shipowner", "salvor") and not conduct_barring
    return {
        "rule_ref": _FACTS["rule_ref"],
        "ordinance_chapter": _FACTS["ordinance_chapter"],
        "incident_date": incident_date,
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
    }


PLUGIN = RulePlugin(
    tool_name="hk_cap434_merchant_shipping_limitation_llmc_eval",
    title="Cap. 434 LLMC tonnage band SDR limitation caps",
    description="Exact integer SDR limitation caps under Cap. 434 Sch. 2 Arts. 4, 6 and 7, including the amended limits from 2017-12-04 and the conduct barring limitation gate.",
    input_schema={
        "type": "object",
        "additionalProperties": False,
        "required": ["incident_date", "gross_tonnage", "claim_type", "claim_amount_milli_sdr", "person_type", "salvor_deemed_tonnage_applies", "passenger_capacity", "personal_act_or_omission", "intent_to_cause_loss", "reckless_with_knowledge_loss_probable"],
        "properties": {
            "incident_date": {"type": "string", "format": "date"},
            "gross_tonnage": {"type": "integer", "minimum": 0},
            "claim_type": {"type": "string", "enum": ["personal_injury_death", "other_claims", "passenger_claims"]},
            "claim_amount_milli_sdr": {"type": "integer", "minimum": 0},
            "person_type": {"type": "string", "enum": ["shipowner", "salvor", "other"]},
            "salvor_deemed_tonnage_applies": {"type": "boolean"},
            "passenger_capacity": {"type": "integer", "minimum": 0},
            "personal_act_or_omission": {"type": "boolean"},
            "intent_to_cause_loss": {"type": "boolean"},
            "reckless_with_knowledge_loss_probable": {"type": "boolean"},
        },
    },
    handler=_handler,
    lean_command="cap434_merchant_shipping_limitation_llmc",
)
