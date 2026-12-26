"""Unit, boundary-sweep, Schedule 1/2 exclusion, and HTTP 422 tests for Cap. 553 ETO plugin."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hk_rules_mcp.mcp_server import RATE_LIMITER, app, execute_tool
from hk_rules_mcp.rules.cap553_eto_esignature_exclusions import (
    INSTRUMENT_TYPES,
    LEAN_THEOREMS,
    REQUIREMENT_KINDS,
    SCHEDULE1_ITEM_MAP,
    SIGNATURE_KINDS,
    TOOL,
)

SUITE_PATH = Path(__file__).resolve().parents[2] / "vectors" / "suites" / "cap553_eto_esignature_exclusions.json"


def test_cap553_official_vectors() -> None:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    assert len(suite["vectors"]) >= 8
    for vec in suite["vectors"]:
        assert vec["source_type"] == "clean_room_synthetic"
        assert vec["tool"] == TOOL
        res = execute_tool(vec["tool"], vec["input"])
        assert res["ok"] is True
        assert res["verification_tier"] == "tier3_lean4_proved"
        assert res["lean_theorems"] == list(LEAN_THEOREMS)
        for key, expected_val in vec["expect"].items():
            assert res[key] == expected_val, f"{vec['id']}: {key} mismatch ({res[key]!r} != {expected_val!r})"


@pytest.mark.parametrize(
    ("execution_date", "eto_in_force", "two_tier", "s5a_in_force", "s5a_2024"),
    [
        ("2000-04-06", False, False, False, False),
        ("2000-04-07", True, False, False, False),
        ("2000-04-08", True, False, False, False),
        ("2004-06-29", True, False, False, False),
        ("2004-06-30", True, True, True, False),
        ("2004-07-01", True, True, True, False),
        ("2024-01-18", True, True, True, False),
        ("2024-01-19", True, True, True, True),
        ("2024-01-20", True, True, True, True),
    ],
)
def test_cap553_effective_date_cutoff_sweeps(
    execution_date: str,
    eto_in_force: bool,
    two_tier: bool,
    s5a_in_force: bool,
    s5a_2024: bool,
) -> None:
    res = execute_tool(
        TOOL,
        {
            "execution_date": execution_date,
            "instrument_type": "general_commercial",
            "requirement_kind": "signature_s6",
            "signature_kind": "electronic_signature",
        },
    )
    assert res["eto_in_force"] is eto_in_force
    assert res["two_tier_s6_in_force"] is two_tier
    assert res["s5a_in_force"] is s5a_in_force
    assert res["s5a_2024_expanded_in_force"] is s5a_2024
    # Private plain e-signature succeeds only on/after 2004-06-30.
    assert res["satisfied"] is two_tier


def test_cap553_all_13_schedule1_items_and_carveouts() -> None:
    seen_items: set[int] = set()
    for inst in INSTRUMENT_TYPES:
        expected_item = SCHEDULE1_ITEM_MAP[inst]
        for req_kind in REQUIREMENT_KINDS:
            res = execute_tool(
                TOOL,
                {
                    "execution_date": "2026-12-26",
                    "instrument_type": inst,
                    "requirement_kind": req_kind,
                    "signature_kind": "digital_signature_recognized_cert",
                    "cert_valid_at_signing": True,
                    "used_within_cert_terms": True,
                },
            )
            assert res["schedule1_item_number"] == expected_item
            if expected_item != 0:
                seen_items.add(expected_item)
                assert res["schedule1_excluded"] is True
                assert res["excluded_by_schedule"] is True
                assert res["satisfied"] is False
                assert res["reason_code"] == "excluded_schedule1"
            else:
                assert res["schedule1_excluded"] is False
                assert res["satisfied"] is True
    assert seen_items == set(range(1, 14))


def test_cap553_override_and_schedule2_distinction() -> None:
    # Override permits electronic form even for a Schedule 1 item.
    ov = execute_tool(
        TOOL,
        {
            "execution_date": "2026-12-26",
            "instrument_type": "will_codicil_testamentary",
            "requirement_kind": "writing_s5",
            "express_rule_permits_override": True,
        },
    )
    assert ov["schedule1_excluded"] is True
    assert ov["excluded_by_schedule"] is False
    assert ov["satisfied"] is True

    # Schedule 2 excludes ss. 5, 5A, 6, 7, 8, but NOT s. 17.
    for req_kind in REQUIREMENT_KINDS:
        res = execute_tool(
            TOOL,
            {
                "execution_date": "2026-12-26",
                "instrument_type": "general_commercial",
                "requirement_kind": req_kind,
                "in_schedule2_court_proceeding": True,
                "signature_kind": "electronic_signature",
            },
        )
        if req_kind == "contract_formation_s17":
            assert res["schedule2_excluded"] is False
            assert res["satisfied"] is True
        else:
            assert res["schedule2_excluded"] is True
            assert res["satisfied"] is False
            assert res["reason_code"] == "excluded_schedule2"


def test_cap553_s6_conditions_and_s7_s8_failures() -> None:
    for field, expected_reason in [
        ("identifies_and_approves", "fail_s6_identity_or_approval"),
        ("method_reliable_appropriate", "fail_s6_reliability"),
        ("recipient_consents", "fail_s6_recipient_consent"),
    ]:
        res = execute_tool(
            TOOL,
            {
                "instrument_type": "general_commercial",
                "requirement_kind": "signature_s6",
                "signature_kind": "electronic_signature",
                field: False,
            },
        )
        assert res["satisfied"] is False
        assert res["reason_code"] == expected_reason

    # Unrecognized digital sig fails gov s. 6(1A).
    gov_unrec = execute_tool(
        TOOL,
        {
            "instrument_type": "general_commercial",
            "requirement_kind": "signature_s6",
            "party_is_government_entity": True,
            "signature_kind": "digital_signature_unrecognized",
            "cert_valid_at_signing": True,
            "used_within_cert_terms": True,
        },
    )
    assert gov_unrec["satisfied"] is False
    assert gov_unrec["reason_code"] == "fail_s6_recognized_cert_required"

    # s. 7 integrity & accessibility failures.
    assert execute_tool(
        TOOL, {"instrument_type": "general_commercial", "requirement_kind": "original_form_s7", "integrity_assured": False}
    )["reason_code"] == "fail_s7_integrity"
    assert execute_tool(
        TOOL,
        {"instrument_type": "general_commercial", "requirement_kind": "original_form_s7", "accessible_for_reference": False},
    )["reason_code"] == "fail_s7_accessibility"

    # s. 8 accessibility & format accuracy failures.
    assert execute_tool(
        TOOL, {"instrument_type": "general_commercial", "requirement_kind": "retention_s8", "accessible_for_reference": False}
    )["reason_code"] == "fail_s8_accessibility"
    assert execute_tool(
        TOOL, {"instrument_type": "general_commercial", "requirement_kind": "retention_s8", "format_accurate": False}
    )["reason_code"] == "fail_s8_format_accuracy"

    # s. 5A pre-2004 and accessibility failure.
    assert execute_tool(
        TOOL, {"execution_date": "2004-06-29", "instrument_type": "general_commercial", "requirement_kind": "service_s5a"}
    )["reason_code"] == "fail_s5a_not_in_force"
    assert execute_tool(
        TOOL,
        {
            "execution_date": "2024-01-18",
            "instrument_type": "general_commercial",
            "requirement_kind": "service_s5a",
            "accessible_for_reference": False,
        },
    )["reason_code"] == "fail_s5a_accessibility"

    # Private missing signature.
    assert execute_tool(
        TOOL, {"instrument_type": "general_commercial", "requirement_kind": "signature_s6", "signature_kind": "none"}
    )["reason_code"] == "fail_s6_missing_signature"

    # Verify all SIGNATURE_KINDS accepted.
    for sig in SIGNATURE_KINDS:
        out = execute_tool(TOOL, {"instrument_type": "general_commercial", "signature_kind": sig})
        assert out["signature_kind"] == sig


def test_cap553_pre_and_post_2004_gov_s6_1a_boundary() -> None:
    pre = execute_tool(
        TOOL,
        {
            "execution_date": "2004-06-29",
            "instrument_type": "general_commercial",
            "requirement_kind": "signature_s6",
            "party_is_government_entity": True,
            "signature_kind": "digital_signature_recognized_cert",
            "cert_valid_at_signing": True,
            "used_within_cert_terms": True,
        },
    )
    assert pre["two_tier_s6_in_force"] is False
    assert pre["satisfied"] is True
    assert pre["signature_regime"] == "s6_pre2004_recognized_digital_sig"
    assert pre["reason_code"] == "ok_s6_pre2004_digital_sig"

    post = execute_tool(
        TOOL,
        {
            "execution_date": "2004-06-30",
            "instrument_type": "general_commercial",
            "requirement_kind": "signature_s6",
            "party_is_government_entity": True,
            "signature_kind": "digital_signature_recognized_cert",
            "cert_valid_at_signing": True,
            "used_within_cert_terms": True,
        },
    )
    assert post["two_tier_s6_in_force"] is True
    assert post["satisfied"] is True
    assert post["signature_regime"] == "s6_1a_government_recognized_digital_sig"
    assert post["reason_code"] == "ok_s6_1a_digital_sig"


def test_cap553_ln141_2014_echeque_carveout_boundary() -> None:
    for d, expected_excl, expected_item, expected_in_force in [
        ("2015-03-31", True, 13, False),
        ("2015-04-01", False, 0, True),
        ("2015-04-02", False, 0, True),
    ]:
        res = execute_tool(
            TOOL,
            {
                "execution_date": d,
                "instrument_type": "negotiable_instrument",
                "requirement_kind": "signature_s6",
                "signature_kind": "electronic_signature",
                "is_non_negotiable_cheque": True,
            },
        )
        assert res["echeque_carveout_in_force"] is expected_in_force
        assert res["schedule1_excluded"] is expected_excl
        assert res["schedule1_item_number"] == expected_item
        assert res["satisfied"] is (not expected_excl)

    # Regular negotiable instrument (not marked "not negotiable") stays excluded post-2015.
    reg = execute_tool(
        TOOL,
        {
            "execution_date": "2015-04-01",
            "instrument_type": "negotiable_instrument",
            "requirement_kind": "signature_s6",
            "signature_kind": "electronic_signature",
            "is_non_negotiable_cheque": False,
        },
    )
    assert reg["schedule1_excluded"] is True
    assert reg["schedule1_item_number"] == 13
    assert reg["satisfied"] is False


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"instrument_type": "unknown_doc"},
        {"instrument_type": "general_commercial", "requirement_kind": "invalid_req"},
        {"instrument_type": "general_commercial", "signature_kind": "biometric"},
        {"instrument_type": "general_commercial", "execution_date": "1899-12-31"},
        {"instrument_type": "general_commercial", "execution_date": "2101-01-01"},
        {"instrument_type": "general_commercial", "execution_date": "2026-02-30"},
        {"instrument_type": "general_commercial", "execution_date": " 2026-12-26"},
        {"instrument_type": "general_commercial", "execution_date": "2026-12-26 "},
        {"instrument_type": "general_commercial", "execution_date": "2026-12-26\n"},
        {"instrument_type": "general_commercial", "execution_date": "\u00a02026-12-26"},
        {"instrument_type": "general_commercial", "execution_date": "2026-12-26\u2003"},
        {"instrument_type": "general_commercial", "execution_date": 20261226},
        {"instrument_type": "general_commercial", "party_is_government_entity": "yes"},
        {"instrument_type": "general_commercial", "extra_field": True},
    ],
)
def test_cap553_http_422_bad_inputs(payload: dict[str, object]) -> None:
    RATE_LIMITER.configure(limit_rpm=200)
    client = TestClient(app)
    try:
        resp = client.post(f"/v1/eval/{TOOL}", json=payload)
        assert resp.status_code == 422, (payload, resp.status_code, resp.text)
    finally:
        RATE_LIMITER.configure(limit_rpm=None)
