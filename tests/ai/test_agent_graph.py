
from ai.agent.graph import (
    build_verified_evidence,
    build_factual_report,
)


def test_build_verified_evidence_ignores_failed_tools():
    tool_results = [
        {
            "tool_name": "get_claim",
            "success": False,
            "result": {
                "success": False,
                "error": "Claim not found",
            },
        }
    ]

    evidence = build_verified_evidence(tool_results)

    assert evidence["claim"] is None
    assert evidence["employee"] is None
    assert evidence["line_items"] == []
    assert evidence["flags"] == []


def test_build_verified_evidence_extracts_claim():
    claim = {"claim_id": 10, "employee_id": 5}
    employee = {"name": "Test Employee", "grade": "G5"}
    line_items = [{"merchant": "Hotel", "amount": 5000}]
    flags = [{"flag_id": 2, "rule_code": "HOTEL_LIMIT"}]

    tool_results = [
        {
            "tool_name": "get_claim",
            "success": True,
            "result": {
                "success": True,
                "claim": claim,
                "employee": employee,
                "line_items": line_items,
                "flags": flags,
            },
        }
    ]

    evidence = build_verified_evidence(tool_results)

    assert evidence["claim"] == claim
    assert evidence["employee"] == employee
    assert evidence["line_items"] == line_items
    assert evidence["flags"] == flags


def test_build_verified_evidence_extracts_currency_conversion():
    conversion = {
        "original_amount": 100,
        "original_currency": "USD",
        "exchange_rate": 83,
        "amount_inr": 8300,
        "target_currency": "INR",
    }

    tool_results = [
        {
            "tool_name": "convert_expense_to_inr",
            "success": True,
            "result": {
                "success": True,
                **conversion,
            },
        }
    ]

    evidence = build_verified_evidence(tool_results)

    assert len(evidence["conversions"]) == 1
    assert evidence["conversions"][0] == conversion


def test_build_verified_evidence_extracts_employee_history():
    history = {
        "employee": {"employee_id": 5},
        "total_claims": 10,
        "flagged_claims": 2,
    }

    tool_results = [
        {
            "tool_name": "get_employee_history",
            "success": True,
            "result": {
                "success": True,
                **history,
            },
        }
    ]

    evidence = build_verified_evidence(tool_results)

    assert evidence["employee_history"] == {
        "success": True,
        **history,
    }


def test_build_verified_evidence_extracts_policy_sources():
    policy_evidence = {
        "semantic_results": [
            {
                "metadata": {
                    "document": "Travel Policy",
                    "page": 5,
                    "section": "Hotel Expenses",
                },
                "chunk_id": "chunk_1",
                "content": "Hotel expenses must follow grade limits.",
            }
        ],
        "structured_results": {
            "hotel_limit": 5000,
        },
    }

    tool_results = [
        {
            "tool_name": "search_policy",
            "success": True,
            "result": {
                "success": True,
                "evidence": policy_evidence,
            },
        }
    ]

    evidence = build_verified_evidence(tool_results)

    assert len(evidence["policy_sources"]) == 1
    assert evidence["policy_sources"][0]["document"] == "Travel Policy"
    assert evidence["policy_sources"][0]["page"] == 5
    assert evidence["structured_policy"] == {
        "hotel_limit": 5000,
    }


def test_build_factual_report_contains_claim_and_employee_details():
    evidence = {
        "claim": {
            "claim_id": 10,
            "employee_id": 5,
            "claim_date": "2026-12-01",
            "submission_date": "2026-12-02",
            "status": "SUBMITTED",
        },
        "employee": {
            "name": "Test Employee",
            "grade": "G5",
            "department": "Engineering",
            "city_tier": "Tier 1",
        },
        "line_items": [],
        "flags": [],
        "conversions": [],
        "employee_history": "Not retrieved",
        "policy_sources": [],
        "structured_policy": {},
    }

    report = build_factual_report(
        evidence,
        "Further investigation is recommended.",
    )

    assert "Claim ID: 10" in report
    assert "Employee ID: 5" in report
    assert "Test Employee" in report
    assert "Engineering" in report
    assert "Further investigation is recommended." in report


def test_build_factual_report_handles_missing_evidence():
    evidence = {
        "claim": None,
        "employee": None,
        "line_items": [],
        "flags": [],
        "conversions": [],
        "employee_history": "Not retrieved",
        "policy_sources": [],
        "structured_policy": {},
    }

    report = build_factual_report(evidence, "")

    assert "Claim ID: Not available" in report
    assert "Name: Not available" in report
    assert "Policy search was not performed." in report
    assert "No relevant structured policy results were retrieved." in report
    assert "Further investigation is required." in report
    assert "No successful evidence tools." in report

