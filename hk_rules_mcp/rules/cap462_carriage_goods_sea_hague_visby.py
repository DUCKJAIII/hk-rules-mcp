"""Cap. 462 Hague-Visby: Art. III r. 6 suit bar / notice, III r. 6bis indemnity,
IV r. 5 SDR package-or-weight cap."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from . import fact_pin_for, load_fact_json, req_bool, req_int, req_iso_date

PACK = "statutes"
FACT_FILE = "facts/cap462_carriage_goods_sea_hague_visby.json"
LEAN_THEOREMS = ("HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_suit_timely_iff", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_notice_timely_iff", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_cap_eq_max", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_payable_le_cap")
_FACTS = load_fact_json(FACT_FILE)
PER_PACKAGE_SDR_CENTS = int(_FACTS["per_package_sdr_cents"])
PER_KG_SDR_CENTS = int(_FACTS["per_kg_sdr_cents"])
SUIT_BAR_YEARS = int(_FACTS["suit_bar_years"])
NON_APPARENT_NOTICE_DAYS = int(_FACTS["non_apparent_notice_days"])
INDEMNITY_MONTHS = int(_FACTS["indemnity_months"])
COMMENCEMENT = date.fromisoformat(str(_FACTS["commencement"]))
ALLOWED_KEYS = {"delivery_or_due_date", "suit_date", "notice_date", "apparent_damage", "agreed_extension_days", "extension_agreed", "packages", "container_enumerated_packages", "container_used", "gross_weight_grams", "claim_amount_sdr_cents", "declared_value_sdr_cents", "nature_value_declared", "intentional_or_reckless", "sdr_hkd_rate_cents_per_sdr", "indemnity_settlement_date", "indemnity_suit_date"}


def _add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def _add_months(d: date, months: int) -> date:
    total = d.year * 12 + (d.month - 1) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def _strict_date(value, key):   
    
    if isinstance(value, str) and value != value.strip(): raise ValueError(f"{key} must not have surrounding whitespace")   
        return req_iso_date(value, 
                                                                                                                                                                              

                            
                                                                                                                                                                              key)

def _opt_date(args: dict[str, Any], key: str) -> date | None:
    value = args.get(key); return None if value is None else _strict_date(value, key)


def evaluate(args: dict[str, Any]) -> dict[str, Any]:
    unknown = sorted(set(args) - ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown field(s): {unknown}")
    delivery = _strict_date(args.get("delivery_or_due_date"), "delivery_or_due_date")
    suit = _strict_date(args.get("suit_date"), "suit_date"); _ = (_ for _ in ()).throw(ValueError("suit_date must not precede delivery_or_due_date")) if suit < delivery else None
    notice = _opt_date(args, "notice_date")
    apparent = req_bool(args, "apparent_damage", default=True)
    ext = req_int(args, "agreed_extension_days", default=0, min_val=0)
    ext_agreed = req_bool(args, "extension_agreed", default=False)
    if ext and not ext_agreed:
        raise ValueError("agreed_extension_days requires extension_agreed")
    packages = req_int(args, "packages", default=0, min_val=0)
    enumerated = req_int(args, "container_enumerated_packages", default=0, min_val=0)
    container = req_bool(args, "container_used", default=False)
    weight = req_int(args, "gross_weight_grams", default=0, min_val=0)
    claim = req_int(args, "claim_amount_sdr_cents", default=0, min_val=0)
    declared = req_int(args, "declared_value_sdr_cents", default=0, min_val=0)
    nature_declared = req_bool(args, "nature_value_declared", default=False)
    intentional = req_bool(args, "intentional_or_reckless", default=False)
    rate = req_int(args, "sdr_hkd_rate_cents_per_sdr", default=0, min_val=0)
    settlement = _opt_date(args, "indemnity_settlement_date")
    indemnity_suit = _opt_date(args, "indemnity_suit_date")
    deadline = _add_years(delivery, SUIT_BAR_YEARS) + timedelta(days=ext)
    notice_deadline = delivery if apparent else delivery + timedelta(days=NON_APPARENT_NOTICE_DAYS)
    effective_packages = enumerated if (container and enumerated) else packages
    package_cap = effective_packages * PER_PACKAGE_SDR_CENTS
    weight_cap = weight * PER_KG_SDR_CENTS // 1000
    statutory = max(package_cap, weight_cap)
    declared_applied = bool(nature_declared and declared > statutory)
    cap = declared if declared_applied else statutory
    cap_basis = "declared_value" if declared_applied else ("weight" if weight_cap > package_cap else "package")
    payable = claim if intentional else min(claim, cap)
    indemnity_deadline = _add_months(settlement, INDEMNITY_MONTHS) if settlement else None
    warnings: list[str] = []
    tier = str(_FACTS.get("verification_tier", "tier3_lean4_proved"))
    if delivery < COMMENCEMENT:
        warnings.append(f"delivery_or_due_date {delivery.isoformat()} predates Cap. 462 commencement {COMMENCEMENT.isoformat()}; the Hague-Visby rules may not govern and the tier is stepped down.")
        tier = "tier1_official_vectors"
    return {
        "ok": True,
        "rule_id": "cap462.carriage_goods_sea_hague_visby",
        "delivery_or_due_date": delivery.isoformat(),
        "suit_date": suit.isoformat(),
        "suit_deadline": deadline.isoformat(),
        "suit_timely": suit <= deadline,
        "suit_barred": suit > deadline,
        "agreed_extension_days": ext,
        "notice_deadline": notice_deadline.isoformat(),
        "notice_timely": (notice <= notice_deadline) if notice else None,
        "prima_facie_delivery": (notice > notice_deadline) if notice else None,
        "effective_packages": effective_packages,
        "package_cap_sdr_cents": package_cap,
        "weight_cap_sdr_cents": weight_cap,
        "statutory_cap_sdr_cents": statutory,
        "declared_value_applied": declared_applied,
        "liability_cap_sdr_cents": cap,
        "cap_basis": cap_basis,
        "cap_unavailable_intentional_or_reckless": intentional,
        "claim_amount_sdr_cents": claim,
        "payable_sdr_cents": payable,
        "liability_cap_hkd_cents": (cap * rate // 100) if rate else None,
        "payable_hkd_cents": (payable * rate // 100) if rate else None,
        "indemnity_deadline": indemnity_deadline.isoformat() if indemnity_deadline else None,
        "indemnity_timely": (indemnity_suit <= indemnity_deadline) if (indemnity_suit and indemnity_deadline) else None,
        "indemnity_window_note": "Art. III r. 6bis window runs 3 months from settlement of the claim or service of process on the carrier, whichever date is supplied as indemnity_settlement_date.",
        "warnings": warnings,
        "verification_tier": tier,
        "fact_file": FACT_FILE,
        "fact_provenance": [fact_pin_for(FACT_FILE)],
        "lean_theorems": list(LEAN_THEOREMS),
        "citations": ["Cap. 462 s. 3 and Schedule Art. III r. 6, III r. 6bis, IV r. 5", "Cap. 462 Schedule Art. IV r. 5(a)-(e) (666.67 SDR per package/unit or 2 SDR per kg)"],
        "source_url": "https://www.elegislation.gov.hk/hk/cap462",
        "notes": "Amounts are integer SDR cents (66667 = 666.67 SDR). Declared nature/value inserted in the bill of lading displaces the IV r. 5 cap only when it exceeds it; intentional or reckless conduct makes the cap unavailable. Notice omitted gives null notice_timely/prima_facie_delivery, not a guessed answer.",
    }


_PROPS = {"delivery_or_due_date": {"type": "string", "format": "date"}, "suit_date": {"type": "string", "format": "date"}, "notice_date": {"type": "string", "format": "date"}, "apparent_damage": {"type": "boolean"}, "agreed_extension_days": {"type": "integer", "minimum": 0}, "extension_agreed": {"type": "boolean"}, "packages": {"type": "integer", "minimum": 0}, "container_enumerated_packages": {"type": "integer", "minimum": 0}, "container_used": {"type": "boolean"}, "gross_weight_grams": {"type": "integer", "minimum": 0}, "claim_amount_sdr_cents": {"type": "integer", "minimum": 0}, "declared_value_sdr_cents": {"type": "integer", "minimum": 0}, "nature_value_declared": {"type": "boolean"}, "intentional_or_reckless": {"type": "boolean"}, "sdr_hkd_rate_cents_per_sdr": {"type": "integer", "minimum": 0}, "indemnity_settlement_date": {"type": "string", "format": "date"}, "indemnity_suit_date": {"type": "string", "format": "date"}}
TOOLS = [{"name": "hk_cap462_carriage_goods_sea_hague_visby_eval", "description": "Cap. 462 Hague-Visby: 1-year Art. III r. 6 suit bar (+ agreed extension), notice window, III r. 6bis 3-month indemnity window, IV r. 5 SDR cap 666.67/package or 2/kg (declared-value and intentional/reckless exceptions). Amounts in SDR cents.", "inputSchema": {"type": "object", "additionalProperties": False, "required": ["delivery_or_due_date", "suit_date"], "properties": _PROPS}}]
HANDLERS = {"hk_cap462_carriage_goods_sea_hague_visby_eval": evaluate}
