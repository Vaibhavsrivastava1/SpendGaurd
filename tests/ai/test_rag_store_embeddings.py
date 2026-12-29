
from unittest.mock import MagicMock

import pytest
from sqlalchemy.dialects import postgresql

from ai.rag import store_embeddings


@pytest.fixture
def sample_records():
    return [
        {
            "chunk_id": "policy_1",
            "text": "Travel policy content",
            "embedding": [0.1, 0.2],
            "metadata": {"document": "travel_policy.pdf"},
        },
        {
            "chunk_id": "policy_2",
            "text": "Receipt policy content",
            "embedding": [0.3, 0.4],
            "metadata": {"document": "receipt_policy.pdf"},
        },
    ]


def test_store_embeddings_returns_when_no_records(monkeypatch):
    session_factory = MagicMock()

    monkeypatch.setattr(store_embeddings, "ingest_documents", lambda: [])
    monkeypatch.setattr(store_embeddings, "SessionLocal", session_factory)

    result = store_embeddings.store_embeddings()

    assert result is None
    session_factory.assert_not_called()


def test_store_embeddings_inserts_all_records(monkeypatch, sample_records):
    db = MagicMock()

    monkeypatch.setattr(
        store_embeddings, "ingest_documents", lambda: sample_records
    )
    monkeypatch.setattr(store_embeddings, "SessionLocal", lambda: db)

    store_embeddings.store_embeddings()

    assert db.execute.call_count == 2
    db.commit.assert_called_once()
    db.rollback.assert_not_called()
    db.close.assert_called_once()


def test_store_embeddings_uses_upsert(monkeypatch, sample_records):
    db = MagicMock()
    statements = []

    db.execute.side_effect = lambda statement: statements.append(statement)

    monkeypatch.setattr(
        store_embeddings, "ingest_documents", lambda: sample_records
    )
    monkeypatch.setattr(store_embeddings, "SessionLocal", lambda: db)

    store_embeddings.store_embeddings()

    assert len(statements) == 2

    for statement in statements:
        sql = str(statement.compile(dialect=postgresql.dialect()))

        assert "ON CONFLICT" in sql.upper()
        assert "DO UPDATE" in sql.upper()


def test_store_embeddings_commits_after_all_records(
    monkeypatch, sample_records
):
    db = MagicMock()
    events = []

    db.execute.side_effect = lambda statement: events.append("execute")
    db.commit.side_effect = lambda: events.append("commit")

    monkeypatch.setattr(
        store_embeddings, "ingest_documents", lambda: sample_records
    )
    monkeypatch.setattr(store_embeddings, "SessionLocal", lambda: db)

    store_embeddings.store_embeddings()

    assert events == ["execute", "execute", "commit"]


def test_store_embeddings_rolls_back_on_database_error(
    monkeypatch, sample_records
):
    db = MagicMock()
    db.execute.side_effect = RuntimeError("Database insert failed")

    monkeypatch.setattr(
        store_embeddings, "ingest_documents", lambda: sample_records
    )
    monkeypatch.setattr(store_embeddings, "SessionLocal", lambda: db)

    with pytest.raises(RuntimeError, match="Database insert failed"):
        store_embeddings.store_embeddings()

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
    db.close.assert_called_once()


def test_store_embeddings_closes_session_on_success(
    monkeypatch, sample_records
):
    db = MagicMock()

    monkeypatch.setattr(
        store_embeddings, "ingest_documents", lambda: sample_records
    )
    monkeypatch.setattr(store_embeddings, "SessionLocal", lambda: db)

    store_embeddings.store_embeddings()

    db.close.assert_called_once()


def test_store_embeddings_closes_session_on_error(
    monkeypatch, sample_records
):
    db = MagicMock()
    db.execute.side_effect = RuntimeError("Database error")

    monkeypatch.setattr(
        store_embeddings, "ingest_documents", lambda: sample_records
    )
    monkeypatch.setattr(store_embeddings, "SessionLocal", lambda: db)

    with pytest.raises(RuntimeError, match="Database error"):
        store_embeddings.store_embeddings()

    db.close.assert_called_once()


def test_store_embeddings_propagates_ingestion_error(monkeypatch):
    session_factory = MagicMock()

    def fail_ingestion():
        raise RuntimeError("Ingestion failed")

    monkeypatch.setattr(store_embeddings, "ingest_documents", fail_ingestion)
    monkeypatch.setattr(store_embeddings, "SessionLocal", session_factory)

    with pytest.raises(RuntimeError, match="Ingestion failed"):
        store_embeddings.store_embeddings()

    session_factory.assert_not_called()
