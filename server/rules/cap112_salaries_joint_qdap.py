"""Cap. 112 s.10(2) Married Joint vs. Separate Salaries Tax Election & Shared HK$60k QDAP+TVC Cap (Tier 3 Lean 4)."""

from __future__ import annotations

from typing import Any

from server.engine import format_hkd
from server.rules import fact_pin_for, req_int

FACT_FILE = "facts/ird_salaries_deductions_2026.json"
MPF_CAP_CENTS = 1_800_000
QDAP_TVC_SHARED_CAP_CENTS = 6_000_000
BASIC_ALLOWANCE_CENTS = 13_200_000
MARRIED_ALLOWANCE_CENTS = 26_400_000

LEAN_THEOREMS = [
    "HKRules.Rules.IRD.Tax2026.qdap_tvc_shared_cap_bounded",
    "HKRules.Rules.IRD.Tax2026.qdap_tvc_shared_cap_monotone",
    "HKRules.Rules.IRD.Tax2026.married_couple_combined_qdap_tvc_le_120k",
    "HKRules.Rules.IRD.Tax2026.optimal_joint_or_separate_le_separate",
]

TOOLS: list[dict[str, Any]] = [
    {
        "name": "hk_salaries_joint_qdap_eval",
        "description": (
            "Proof-carrying Hong Kong Cap. 112 s.10(1)/s.10(2)/s.10(3) Married Couple Joint vs. Separate "
            "Salaries Tax election and s.26O/s.26S shared HK$60,000 QDAP + TVC deduction cap evaluator "
            "(Tier 3 Lean 4.36.0 verified). Prevents joint-assessment progressive-band backfire on dual-earner "
            "couples and enforces per-taxpayer HK$60,000 shared QDAP + TVC clamping."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "spouse1_gross_income_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 1 annual gross employment income in exact HK cents.",
                },
                "spouse1_mpf_paid_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 1 mandatory MPF contributions paid in HK cents (clamped at HK$18,000; default 0).",
                },
                "spouse1_qdap_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 1 Qualifying Deferred Annuity Policy premiums in HK cents (shares HK$60,000 cap with TVC; default 0).",
                },
                "spouse1_tvc_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 1 MPF Tax Deductible Voluntary Contributions in HK cents (shares HK$60,000 cap with QDAP; default 0).",
                },
                "spouse1_other_deductions_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 1 other allowable concessionary deductions in HK cents (default 0).",
                },
                "spouse1_extra_allowances_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 1 additional personal allowances beyond HK$132,000 basic allowance in HK cents (default 0).",
                },
                "spouse2_gross_income_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 2 annual gross employment income in exact HK cents.",
                },
                "spouse2_mpf_paid_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 2 mandatory MPF contributions paid in HK cents (clamped at HK$18,000; default 0).",
                },
                "spouse2_qdap_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 2 Qualifying Deferred Annuity Policy premiums in HK cents (shares HK$60,000 cap with TVC; default 0).",
                },
                "spouse2_tvc_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 2 MPF Tax Deductible Voluntary Contributions in HK cents (shares HK$60,000 cap with QDAP; default 0).",
                },
                "spouse2_other_deductions_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 2 other allowable concessionary deductions in HK cents (default 0).",
                },
                "spouse2_extra_allowances_cents": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spouse 2 additional personal allowances beyond HK$132,000 basic allowance in HK cents (default 0).",
                },
            },
            "required": ["spouse1_gross_income_cents", "spouse2_gross_income_cents"],
        },
    }
]


def _prog_cents(nci: int) -> int:
    if nci <= 5_000_000:
        return (nci * 2) // 100
    if nci <= 10_000_000:
        return 100_000 + ((nci - 5_000_000) * 6) // 100
    if nci <= 15_000_000:
        return 400_000 + ((nci - 10_000_000) * 10) // 100
    if nci <= 20_000_000:
        return 900_000 + ((nci - 15_000_000) * 14) // 100
    return 1_600_000 + ((nci - 20_000_000) * 17) // 100


def _std_cents(net_inc: int) -> int:
    if net_inc <= 500_000_000:
        return (net_inc * 15) // 100
    return 75_000_000 + ((net_inc - 500_000_000) * 16) // 100


def eval_salaries_joint_qdap(
    *,
    spouse1_gross_income_cents: int,
    spouse2_gross_income_cents: int,
    spouse1_mpf_paid_cents: int = 0,
    spouse1_qdap_cents: int = 0,
    spouse1_tvc_cents: int = 0,
    spouse1_other_deductions_cents: int = 0,
    spouse1_extra_allowances_cents: int = 0,
    spouse2_mpf_paid_cents: int = 0,
    spouse2_qdap_cents: int = 0,
    spouse2_tvc_cents: int = 0,
    spouse2_other_deductions_cents: int = 0,
    spouse2_extra_allowances_cents: int = 0,
) -> dict[str, Any]:
    vals = (
        spouse1_gross_income_cents,
        spouse1_mpf_paid_cents,
        spouse1_qdap_cents,
        spouse1_tvc_cents,
        spouse1_other_deductions_cents,
        spouse1_extra_allowances_cents,
        spouse2_gross_income_cents,
        spouse2_mpf_paid_cents,
        spouse2_qdap_cents,
        spouse2_tvc_cents,
        spouse2_other_deductions_cents,
        spouse2_extra_allowances_cents,
    )
    if any(v < 0 for v in vals):
        raise ValueError("Salaries Tax income, MPF, QDAP, TVC, deductions, and allowances must be non-negative.")

    q1 = min(spouse1_qdap_cents + spouse1_tvc_cents, QDAP_TVC_SHARED_CAP_CENTS)
    q2 = min(spouse2_qdap_cents + spouse2_tvc_cents, QDAP_TVC_SHARED_CAP_CENTS)
    m1 = min(spouse1_mpf_paid_cents, MPF_CAP_CENTS)
    m2 = min(spouse2_mpf_paid_cents, MPF_CAP_CENTS)

    net1 = max(0, spouse1_gross_income_cents - (m1 + q1 + spouse1_other_deductions_cents))
    net2 = max(0, spouse2_gross_income_cents - (m2 + q2 + spouse2_other_deductions_cents))

    allow1 = BASIC_ALLOWANCE_CENTS + spouse1_extra_allowances_cents
    allow2 = BASIC_ALLOWANCE_CENTS + spouse2_extra_allowances_cents
    tax1 = min(_prog_cents(max(0, net1 - allow1)), _std_cents(net1))
    tax2 = min(_prog_cents(max(0, net2 - allow2)), _std_cents(net2))
    sep_total = tax1 + tax2

    joint_net = net1 + net2
    joint_allow = MARRIED_ALLOWANCE_CENTS + spouse1_extra_allowances_cents + spouse2_extra_allowances_cents
    joint_prog = _prog_cents(max(0, joint_net - joint_allow))
    joint_std = _std_cents(joint_net)
    joint_total = min(joint_prog, joint_std)

    joint_recommended = joint_total < sep_total
    optimal_tax = joint_total if joint_recommended else sep_total
    savings = (sep_total - joint_total) if joint_recommended else (joint_total - sep_total)

    res: dict[str, Any] = {
        "ok": True,
        "rule_id": "ird.salaries_tax.joint_qdap_2026",
        "verification_tier": "tier3_lean4_proved",
        "regime_applied": (
            "Cap. 112 s.10(1)/s.10(2)/s.10(3) Married Joint vs. Separate Salaries Tax Election & "
            "s.26O/s.26S Shared HK$60,000 QDAP + TVC Cap (2025/26 & 2026/27 rate schedule)"
        ),
        "spouse1_capped_qdap_tvc_cents": q1,
        "spouse2_capped_qdap_tvc_cents": q2,
        "spouse1_separate_tax_cents": tax1,
        "spouse2_separate_tax_cents": tax2,
        "separate_total_tax_cents": sep_total,
        "separate_total_tax_hkd": format_hkd(sep_total),
        "joint_net_income_cents": joint_net,
        "joint_progressive_tax_cents": joint_prog,
        "joint_standard_tax_cents": joint_std,
        "joint_total_tax_cents": joint_total,
        "joint_total_tax_hkd": format_hkd(joint_total),
        "optimal_tax_cents": optimal_tax,
        "optimal_tax_hkd": format_hkd(optimal_tax),
        "joint_assessment_recommended": joint_recommended,
        "election_savings_cents": savings,
        "election_savings_hkd": format_hkd(savings),
        "fact_provenance": [fact_pin_for(FACT_FILE)],
        "lean_theorems": list(LEAN_THEOREMS),
    }

    if joint_total > sep_total:
        res["stale_weight_warning"] = (
            "Electing joint Salaries Tax assessment under Cap. 112 s.10(2) collapses two separate "
            "2%/6%/10%/14% progressive band ladders into a single ladder, increasing tax on dual-earner couples."
        )
    elif (spouse1_qdap_cents + spouse1_tvc_cents > QDAP_TVC_SHARED_CAP_CENTS) or (
        spouse2_qdap_cents + spouse2_tvc_cents > QDAP_TVC_SHARED_CAP_CENTS
    ):
        res["stale_weight_warning"] = (
            "Cap. 112 s.26O and s.26S impose a single shared HK$60,000 aggregate ceiling across "
            "QDAP premiums and MPF TVC contributions per taxpayer (not HK$60,000 each)."
        )
    return res


def handle_hk_salaries_joint_qdap_eval(arguments: dict[str, Any]) -> dict[str, Any]:
    return eval_salaries_joint_qdap(
        spouse1_gross_income_cents=req_int(arguments, "spouse1_gross_income_cents", min_val=0),
        spouse1_mpf_paid_cents=req_int(arguments, "spouse1_mpf_paid_cents", default=0, min_val=0),
        spouse1_qdap_cents=req_int(arguments, "spouse1_qdap_cents", default=0, min_val=0),
        spouse1_tvc_cents=req_int(arguments, "spouse1_tvc_cents", default=0, min_val=0),
        spouse1_other_deductions_cents=req_int(arguments, "spouse1_other_deductions_cents", default=0, min_val=0),
        spouse1_extra_allowances_cents=req_int(arguments, "spouse1_extra_allowances_cents", default=0, min_val=0),
        spouse2_gross_income_cents=req_int(arguments, "spouse2_gross_income_cents", min_val=0),
        spouse2_mpf_paid_cents=req_int(arguments, "spouse2_mpf_paid_cents", default=0, min_val=0),
        spouse2_qdap_cents=req_int(arguments, "spouse2_qdap_cents", default=0, min_val=0),
        spouse2_tvc_cents=req_int(arguments, "spouse2_tvc_cents", default=0, min_val=0),
        spouse2_other_deductions_cents=req_int(arguments, "spouse2_other_deductions_cents", default=0, min_val=0),
        spouse2_extra_allowances_cents=req_int(arguments, "spouse2_extra_allowances_cents", default=0, min_val=0),
    )


HANDLERS = {"hk_salaries_joint_qdap_eval": handle_hk_salaries_joint_qdap_eval}
