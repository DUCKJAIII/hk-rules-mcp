"""Cap. 462 Hague-Visby suit bar, notice window and SDR liability cap."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from . import fact_pin_for, req_iso_date

PACK = "statutes"
FACT_FILE = "facts/cap462_carriage_goods_sea_hague_visby.json"
LEAN_THEOREMS = ("HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_suit_timely_iff", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_notice_timely_iff", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_cap_eq_max", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_payable_le_cap", "HKRules.Rules.Cap462.CarriageGoodsSeaHagueVisby.cap462_indemnity_timely_iff")

PER_PACKAGE_SDR_CENTS = 66667
PER_KG_SDR_CENTS = 200
SUIT_BAR_YEARS = 1
NON_APPARENT_NOTICE_DAYS = 3
INDEMNITY_MONTHS = 3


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


def _int(args: dict[str, Any], key: str, default: int = 0) -> int:
    value = args.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{key} must be an integer")
    if value < 0:
        raise ValueError(f"{key} must not be negative")
    return value


def _bool(args: dict[str, Any], key: str, default: bool = False) -> bool:
    value = args.get(key, default)
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be a boolean")
    return value


def _opt_date(args: dict[str, Any], key: str) -> date | None:
    if args.get(key) is None:
        return None
    return req_iso_date(args.get(key), key)


def evaluate(args: dict[str, Any]) -> dict[str, Any]:
    delivery = req_iso_date(args.get("delivery_or_due_date"), "delivery_or_due_date")
    suit = req_iso_date(args.get("suit_date"), "suit_date")
    notice = _opt_date(args, "notice_date")
    apparent = _bool(args, "apparent_damage", True)
    extension_days = _int(args, "agreed_extension_days")
    extension_agreed = _bool(args, "extension_agreed", extension_days > 0)
    if extension_days and not extension_agreed:
        raise ValueError("agreed_extension_days requires extension_agreed")
    packages = _int(args, "packages")
    enumerated = _int(args, "container_enumerated_packages")
    container_used = _bool(args, "container_used")
    weight_grams = _int(args, "gross_weight_grams")
    claim_cents = _int(args, "claim_amount_sdr_cents")
    declared_cents = _int(args, "declared_value_sdr_cents")
    declared = _bool(args, "nature_value_declared")
    intentional = _bool(args, "intentional_or_reckless")
    rate_cents = _int(args, "sdr_hkd_rate_cents_per_sdr")
    settlement = _opt_date(args, "indemnity_settlement_date")
    indemnity_suit = _opt_date(args, "indemnity_suit_date")

    suit_deadline = _add_years(delivery, SUIT_BAR_YEARS) + timedelta(days=extension_days)
    suit_timely = suit <= suit_deadline
    notice_deadline = delivery if apparent else delivery + timedelta(days=NON_APPARENT_NOTICE_DAYS)
    notice_timely = notice is not None and notice <= notice_deadline
    effective_packages = enumerated if container_used and enumerated else packages
    package_cap = PER_PACKAGE_SDR_CENTS * effective_packages
    weight_cap = weight_grams * PER_KG_SDR_CENTS // 1000
    statutory_cap = max(package_cap, weight_cap)
    cap = statutory_cap
    declared_applied = False
    if declared and declared_cents > cap:
        cap = declared_cents
        declared_applied = True
    payable = claim_cents if intentional else min(claim_cents, cap)
    indemnity_deadline = _add_months(settlement, INDEMNITY_MONTHS) if settlement else None
    indemnity_timely = None
    if indemnity_deadline is not None and indemnity_suit is not None:
        indemnity_timely = indemnity_suit <= indemnity_deadline
    result: dict[str, Any] = {
        "delivery_or_due_date": delivery.isoformat(),
        "suit_date": suit.isoformat(),
        "suit_deadline": suit_deadline.isoformat(),
        "suit_timely": suit_timely,
        "suit_barred": not suit_timely,
        "agreed_extension_days": extension_days,
        "notice_deadline": notice_deadline.isoformat(),
        "notice_timely": notice_timely,
        "prima_facie_delivery": not notice_timely,
        "effective_packages": effective_packages,
        "package_cap_sdr_cents": package_cap,
        "weight_cap_sdr_cents": weight_cap,
        "statutory_cap_sdr_cents": statutory_cap,
        "liability_cap_sdr_cents": cap,
        "declared_value_applied": declared_applied,
        "cap_basis": "package" if package_cap >= weight_cap else "weight",
        "claim_amount_sdr_cents": claim_cents,
        "payable_sdr_cents": payable,
        "cap_unavailable_intentional_or_reckless": intentional,
        "indemnity_deadline": indemnity_deadline.isoformat() if indemnity_deadline else None,
        "indemnity_timely": indemnity_timely,
        "ok": True,
        "rule_id": "cap462.carriage_goods_sea_hague_visby",
        "verification_tier": "tier3_lean4_proved",
        "lean_theorems": list(LEAN_THEOREMS),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
        "citations": [
            "Cap. 462 s. 3 and Schedule, Hague-Visby Rules Article III rule 6",
            "Cap. 462 Schedule, Hague-Visby Rules Article III rule 6bis",
            "Cap. 462 Schedule, Hague-Visby Rules Article IV rule 5",
        ],
        "source_url": "https://www.elegislation.gov.hk/hk/cap462",
        "notes": "SDR amounts are integer hundredths of one SDR. Any HKD conversion uses only the caller supplied rate.",
    }
    if rate_cents:
        result["payable_hkd_cents"] = payable * rate_cents // 100
        result["liability_cap_hkd_cents"] = cap * rate_cents // 100
    return result


_PROPS: dict[str, Any] = {
    "delivery_or_due_date": {"type": "string", "format": "date"},
    "suit_date": {"type": "string", "format": "date"},
    "notice_date": {"type": "string", "format": "date"},
    "apparent_damage": {"type": "boolean", "default": True},
    "agreed_extension_days": {"type": "integer", "minimum": 0, "default": 0},
    "extension_agreed": {"type": "boolean", "default": False},
    "packages": {"type": "integer", "minimum": 0, "default": 0},
    "container_used": {"type": "boolean", "default": False},
    "container_enumerated_packages": {"type": "integer", "minimum": 0, "default": 0},
    "gross_weight_grams": {"type": "integer", "minimum": 0, "default": 0},
    "claim_amount_sdr_cents": {"type": "integer", "minimum": 0, "default": 0},
    "declared_value_sdr_cents": {"type": "integer", "minimum": 0, "default": 0},
    "nature_value_declared": {"type": "boolean", "default": False},
    "intentional_or_reckless": {"type": "boolean", "default": False},
    "sdr_hkd_rate_cents_per_sdr": {"type": "integer", "minimum": 0, "default": 0},
    "indemnity_settlement_date": {"type": "string", "format": "date"},
    "indemnity_suit_date": {"type": "string", "format": "date"},
}

TOOLS = [
    {
        "name": "hk_cap462_carriage_goods_sea_hague_visby_eval",
        "description": "Cap. 462 Hague-Visby one year suit bar, notice window, indemnity window and higher of 666.67 SDR per package or 2 SDR per kilogram liability cap in integer SDR cents.",
        "inputSchema": {
            "type": "object",
            "properties": _PROPS,
            "required": ["delivery_or_due_date", "suit_date"],
            "additionalProperties": False,
        },
    }
]

HANDLERS = {"hk_cap462_carriage_goods_sea_hague_visby_eval": evaluate}
