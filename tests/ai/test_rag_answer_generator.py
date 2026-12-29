
from unittest.mock import MagicMock

import pytest

from ai.rag import answer_generator


def test_generate_policy_answer_returns_fallback_without_evidence():
    result = answer_generator.generate_policy_answer(
        "What is the meal limit?",
        {"structured_results": {}, "semantic_results": []},
    )

    assert result == {
        "answer": "I could not find supporting policy information.",
        "citations": [],
    }


def test_generate_policy_answer_with_structured_evidence(monkeypatch):
    evidence = {
        "structured_results": {
            "per_diem": {
                "meal_limit_inr": 800,
                "source": "per_diem_table.csv",
                "record_id": "PD_001",
            }
        },
        "semantic_results": [],
    }

    response = MagicMock()
    response.json.return_value = {
        "message": {"content": "The meal limit is ₹800."}
    }

    post = MagicMock(return_value=response)
    monkeypatch.setattr(answer_generator.requests, "post", post)

    result = answer_generator.generate_policy_answer(
        "What is the meal limit?",
        evidence,
    )

    assert result["answer"] == "The meal limit is ₹800."
    assert result["citations"] == [
        {
            "document": "per_diem_table.csv",
            "page": None,
            "section": "per_diem",
            "record_id": "PD_001",
        }
    ]

    response.raise_for_status.assert_called_once()
    post.assert_called_once()


def test_generate_policy_answer_with_semantic_citation(monkeypatch):
    evidence = {
        "structured_results": {},
        "semantic_results": [
            {
                "content": "Employees must submit receipts.",
                "metadata": {
                    "document": "expense_policy.pdf",
                    "page": 4,
                    "section": "Receipt Requirements",
                },
            }
        ],
    }

    response = MagicMock()
    response.json.return_value = {
        "message": {"content": "Receipts are required."}
    }

    monkeypatch.setattr(
        answer_generator.requests,
        "post",
        MagicMock(return_value=response),
    )

    result = answer_generator.generate_policy_answer(
        "Are receipts required?",
        evidence,
    )

    assert result["answer"] == "Receipts are required."
    assert result["citations"] == [
        {
            "document": "expense_policy.pdf",
            "page": 4,
            "section": "Receipt Requirements",
        }
    ]


def test_generate_policy_answer_deduplicates_citations(monkeypatch):
    evidence = {
        "structured_results": {},
        "semantic_results": [
            {
                "content": "First chunk",
                "metadata": {
                    "document": "expense_policy.pdf",
                    "page": 4,
                    "section": "Receipts",
                },
            },
            {
                "content": "Second chunk",
                "metadata": {
                    "document": "expense_policy.pdf",
                    "page": 4,
                    "section": "Receipts",
                },
            },
        ],
    }

    response = MagicMock()
    response.json.return_value = {
        "message": {"content": "Receipts are required."}
    }

    monkeypatch.setattr(
        answer_generator.requests,
        "post",
        MagicMock(return_value=response),
    )

    result = answer_generator.generate_policy_answer("Receipt policy", evidence)

    assert len(result["citations"]) == 1


def test_generate_policy_answer_excludes_structured_tables_from_semantic_citations(
    monkeypatch,
):
    evidence = {
        "structured_results": {},
        "semantic_results": [
            {
                "content": "Per diem row",
                "metadata": {
                    "document": "per_diem_table.csv",
                    "page": None,
                    "section": None,
                },
            },
            {
                "content": "Approval row",
                "metadata": {
                    "document": "approval_matrix.csv",
                    "page": None,
                    "section": None,
                },
            },
        ],
    }

    response = MagicMock()
    response.json.return_value = {
        "message": {"content": "Policy details found."}
    }

    monkeypatch.setattr(
        answer_generator.requests,
        "post",
        MagicMock(return_value=response),
    )

    result = answer_generator.generate_policy_answer("Policy details", evidence)

    assert result["citations"] == []


def test_generate_policy_answer_raises_http_error(monkeypatch):
    response = MagicMock()
    response.raise_for_status.side_effect = RuntimeError("Ollama unavailable")

    monkeypatch.setattr(
        answer_generator.requests,
        "post",
        MagicMock(return_value=response),
    )

    evidence = {
        "structured_results": {},
        "semantic_results": [
            {"content": "Policy text", "metadata": {"document": "policy.pdf"}}
        ],
    }

    with pytest.raises(RuntimeError, match="Ollama unavailable"):
        answer_generator.generate_policy_answer("Policy question", evidence)


def test_generate_policy_answer_sends_expected_request(monkeypatch):
    response = MagicMock()
    response.json.return_value = {
        "message": {"content": "Answer"}
    }

    post = MagicMock(return_value=response)
    monkeypatch.setattr(answer_generator.requests, "post", post)

    evidence = {
        "structured_results": {},
        "semantic_results": [
            {
                "content": "Receipt required",
                "metadata": {"document": "policy.pdf"},
            }
        ],
    }

    answer_generator.generate_policy_answer("Receipt policy", evidence)

    args, kwargs = post.call_args

    assert args[0] == answer_generator.OLLAMA_URL
    assert kwargs["json"]["model"] == answer_generator.MODEL_NAME
    assert kwargs["json"]["stream"] is False
    assert kwargs["json"]["options"]["temperature"] == 0.1
    assert kwargs["timeout"] == 120
    assert "Receipt policy" in kwargs["json"]["messages"][0]["content"]
    assert "Receipt required" in kwargs["json"]["messages"][0]["content"]
