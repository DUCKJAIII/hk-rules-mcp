"""Cap. 462 Hague-Visby suit bar, notice window and SDR liability cap."""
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

ALLOWED_KEYS = {
    "delivery_or_due_date", "suit_date", "notice_date", "apparent_damage",
    "extension_days", "extension_agreed", "packages_or_units", "container_enumerated_packages",
    "weight_grams", "claim_sdr_cents", "declared_value_sdr_cents", "declared_value_in_bill",
    "intentional_or_reckless", "sdr_hkd_rate_cents", "settlement_date", "indemnity_suit_date",
}


def _add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def _add_months(d: date, months: int) -> date:
    total = d.year * 12 + (d.month - 1) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _opt_date(args: dict[str, Any], key: str) -> date | None:
    if args.get(key) is None:
        return None
    return req_iso_date(args.get(key), key)


def evaluate(args: dict[str, Any]) -> dict[str, Any]:
    unknown = sorted(set(args) - ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown field(s): {unknown}")
    delivery = req_iso_date(args.get("delivery_or_due_date"), "delivery_or_due_date")
    suit = req_iso_date(args.get("suit_date"), "suit_date")
    notice = _opt_date(args, "notice_date")
    apparent = req_bool(args, "apparent_damage", default=True)
    extension_days = req_int(args, "extension_days", default=0, min_val=0)
    extension_agreed = req_bool(args, "extension_agreed", default=False)
    if extension_days and not extension_agreed:
        raise ValueError("extension_days requires extension_agreed")
    packages = req_int(args, "packages_or_units", default=0, min_val=0)
    enumerated = req_int(args, "container_enumerated_packages", default=0, min_val=0)
    weight_grams = req_int(args, "weight_grams", default=0, min_val=0)
    claim = req_int(args, "claim_sdr_cents", default=0, min_val=0)
    declared = req_int(args, "declared_value_sdr_cents", default=0, min_val=0)
    declared_in_bill = req_bool(args, "declared_value_in_bill", default=False)
    intentional = req_bool(args, "intentional_or_reckless", default=False)
    rate = req_int(args, "sdr_hkd_rate_cents", default=0, min_val=0)
    settlement = _opt_date(args, "settlement_date")
    indemnity_suit = _opt_date(args, "indemnity_suit_date")
    suit_deadline = _add_years(delivery, SUIT_BAR_YEARS) + timedelta(days=extension_days)
    notice_deadline = delivery if apparent else delivery + timedelta(days=NON_APPARENT_NOTICE_DAYS)
    effective_packages = enumerated if enumerated else packages
    package_cap = effective_packages * PER_PACKAGE_SDR_CENTS
    weight_cap = (weight_grams * PER_KG_SDR_CENTS) // 1000
    statutory_cap = max(package_cap, weight_cap)
    declared_applied = bool(declared_in_bill and declared > statutory_cap)
    cap = declared if declared_applied else statutory_cap
    cap_basis = "declared_value" if declared_applied else ("weight" if weight_cap > package_cap else "package")
    payable = claim if intentional else min(claim, cap)
    indemnity_deadline = _add_months(settlement, INDEMNITY_MONTHS) if settlement else None
    warnings: list[str] = []
    tier = str(_FACTS.get("verification_tier", "tier3_lean4_proved"))
    if delivery < COMMENCEMENT:
        warnings.append(f"delivery_or_due_date {delivery.isoformat()} predates Cap. 462 commencement {COMMENCEMENT.isoformat()}; the Hague-Visby rules may not govern and the tier is stepped down.")
        tier = "tier1_official_vectors"
    result: dict[str, Any] = {
        "suit_deadline": suit_deadline.isoformat(),
        "suit_timely": suit <= suit_deadline,
        "notice_deadline": notice_deadline.isoformat(),
        "notice_timely": (notice <= notice_deadline) if notice else None,
        "prima_facie_evidence": (notice > notice_deadline) if notice else None,
        "effective_packages": effective_packages,
        "package_cap_sdr_cents": package_cap,
        "weight_cap_sdr_cents": weight_cap,
        "statutory_cap_sdr_cents": statutory_cap,
        "declared_value_applied": declared_applied,
        "cap_sdr_cents": cap,
        "cap_basis": cap_basis,
        "cap_available": not intentional,
        "payable_sdr_cents": payable,
        "indemnity_deadline": indemnity_deadline.isoformat() if indemnity_deadline else None,
        "indemnity_timely": (indemnity_suit <= indemnity_deadline) if (indemnity_suit and indemnity_deadline) else None,
        "indemnity_window_note": "Art. III r. 6bis indemnity window runs 3 months from settlement of the claim or service of process on the carrier, whichever the settlement_date input represents.",
        "warnings": warnings,
        "verification_tier": tier,
        "fact_file": FACT_FILE,
        "fact_pin": fact_pin_for(FACT_FILE),
        "lean_theorems": list(LEAN_THEOREMS),
    }
    if rate:
        result["cap_hkd_cents"] = cap * rate // 100
        result["payable_hkd_cents"] = payable * rate // 100
    return result


TOOLS = [
    {
        "name": "cap462_carriage_goods_sea_hague_visby_eval",
        "description": "Cap. 462 Hague-Visby Art. III r. 6 suit bar (1 year plus agreed extension), notice window (at removal if apparent, else 3 days), Art. IV r. 5 SDR package/weight cap with declared-value and intentional/reckless handling, and Art. III r. 6bis 3-month indemnity window. Amounts are integer SDR cents.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["delivery_or_due_date", "suit_date"],
            "properties": {
                "delivery_or_due_date": {"type": "string", "format": "date"},
                "suit_date": {"type": "string", "format": "date"},
                "notice_date": {"type": "string", "format": "date"},
                "apparent_damage": {"type": "boolean", "default": True},
                "extension_days": {"type": "integer", "minimum": 0, "default": 0},
                "extension_agreed": {"type": "boolean", "default": False},
                "packages_or_units": {"type": "integer", "minimum": 0, "default": 0},
                "container_enumerated_packages": {"type": "integer", "minimum": 0, "default": 0},
                "weight_grams": {"type": "integer", "minimum": 0, "default": 0},
                "claim_sdr_cents": {"type": "integer", "minimum": 0, "default": 0},
                "declared_value_sdr_cents": {"type": "integer", "minimum": 0, "default": 0},
                "declared_value_in_bill": {"type": "boolean", "default": False},
                "intentional_or_reckless": {"type": "boolean", "default": False},
                "sdr_hkd_rate_cents": {"type": "integer", "minimum": 0, "default": 0},
                "settlement_date": {"type": "string", "format": "date"},
                "indemnity_suit_date": {"type": "string", "format": "date"},
            },
        },
    }
]


def handle(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name != TOOLS[0]["name"]:
        raise ValueError(f"Unknown tool: {name}")
    return evaluate(args)
