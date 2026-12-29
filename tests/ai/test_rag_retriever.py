from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ai.rag import retriever


def test_empty_query_raises_error():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        retriever.retrieve_policy("")


def test_whitespace_query_raises_error():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        retriever.retrieve_policy("   ")


@pytest.mark.parametrize("top_k", [0, -1, 21, 100])
def test_invalid_top_k_raises_error(top_k):
    with pytest.raises(ValueError, match="top_k must be between 1 and 20"):
        retriever.retrieve_policy("travel policy", top_k=top_k)


def test_retrieve_policy_returns_formatted_chunks(monkeypatch):
    fake_chunks = [
        (
            SimpleNamespace(
                chunk_id="policy_1",
                content="Hotel expenses must follow policy.",
                metadata_json={"document": "travel_policy.txt", "page": 2},
            ),
            0.123456,
        ),
        (
            SimpleNamespace(
                chunk_id="policy_2",
                content="Meal expenses have a defined limit.",
                metadata_json={"document": "travel_policy.txt", "page": 3},
            ),
            0.256789,
        ),
    ]

    fake_db = MagicMock()
    fake_db.execute.return_value.all.return_value = fake_chunks

    monkeypatch.setattr(
        retriever,
        "generate_embedding",
        lambda query: [0.1, 0.2, 0.3],
    )
    monkeypatch.setattr(retriever, "SessionLocal", lambda: fake_db)

    results = retriever.retrieve_policy("hotel reimbursement")

    assert len(results) == 2

    assert results[0] == {
        "chunk_id": "policy_1",
        "content": "Hotel expenses must follow policy.",
        "metadata": {"document": "travel_policy.txt", "page": 2},
        "similarity": 0.8765,
    }

    assert results[1]["chunk_id"] == "policy_2"
    assert results[1]["similarity"] == 0.7432

    fake_db.close.assert_called_once()


def test_retrieve_policy_passes_query_to_embedding_generator(monkeypatch):
    fake_db = MagicMock()
    fake_db.execute.return_value.all.return_value = []

    embedding_mock = MagicMock(return_value=[0.1, 0.2])

    monkeypatch.setattr(retriever, "generate_embedding", embedding_mock)
    monkeypatch.setattr(retriever, "SessionLocal", lambda: fake_db)

    retriever.retrieve_policy("hotel reimbursement")

    embedding_mock.assert_called_once_with("hotel reimbursement")


def test_retrieve_policy_returns_empty_list_when_no_matches(monkeypatch):
    fake_db = MagicMock()
    fake_db.execute.return_value.all.return_value = []

    monkeypatch.setattr(
        retriever,
        "generate_embedding",
        lambda query: [0.1, 0.2],
    )
    monkeypatch.setattr(retriever, "SessionLocal", lambda: fake_db)

    results = retriever.retrieve_policy("unknown policy")

    assert results == []
    fake_db.close.assert_called_once()


def test_database_closes_when_query_fails(monkeypatch):
    fake_db = MagicMock()
    fake_db.execute.side_effect = RuntimeError("Database error")

    monkeypatch.setattr(
        retriever,
        "generate_embedding",
        lambda query: [0.1, 0.2],
    )
    monkeypatch.setattr(retriever, "SessionLocal", lambda: fake_db)

    with pytest.raises(RuntimeError, match="Database error"):
        retriever.retrieve_policy("travel policy")

    fake_db.close.assert_called_once()
    