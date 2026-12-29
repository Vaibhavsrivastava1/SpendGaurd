
import csv

import pytest

from ai.rag import ingest


def test_load_policy_text_combines_page_chunks(monkeypatch):
    pages = [
        {
            "text": "First page content",
            "metadata": {"document": "policy.pdf", "page": 1},
        },
        {
            "text": "Second page content",
            "metadata": {"document": "policy.pdf", "page": 2},
        },
    ]

    def fake_split_document(text, document_name, page, section):
        return [{"text": text, "page": page, "section": section}]

    monkeypatch.setattr(ingest, "load_document", lambda path: pages)
    monkeypatch.setattr(ingest, "split_document", fake_split_document)

    result = ingest.load_policy_text()

    assert len(result) == 2
    assert result[0]["text"] == "First page content"
    assert result[1]["text"] == "Second page content"
    assert result[0]["section"] == "Travel and Expense Policy"


def test_load_policy_text_uses_expected_file(monkeypatch):
    captured = {}

    def fake_load_document(path):
        captured["path"] = path
        return []

    monkeypatch.setattr(ingest, "load_document", fake_load_document)

    assert ingest.load_policy_text() == []
    assert captured["path"].endswith("travel_expense_policy.txt")


def test_load_csv_records_creates_expected_records(tmp_path, monkeypatch):
    csv_file = tmp_path / "per_diem_table.csv"
    csv_file.write_text(
        " grade , city_tier , meal_limit_inr \n"
        " G3 , TIER_2 , 800 \n"
        " G4 , TIER_1 , 1200 \n",
        encoding="utf-8",
    )

    monkeypatch.setattr(ingest, "DOCUMENTS_DIR", tmp_path)

    records = ingest.load_csv_records("per_diem_table.csv")

    assert len(records) == 2
    assert records[0] == {
        "chunk_id": "per_diem_table_row_1",
        "text": "grade: G3; city_tier: TIER_2; meal_limit_inr: 800",
        "metadata": {
            "document": "per_diem_table.csv",
            "record_id": "row_1",
            "row_number": 1,
            "section": "per_diem_table",
            "grade": "G3",
            "city_tier": "TIER_2",
            "meal_limit_inr": "800",
        },
    }


def test_load_csv_records_handles_utf8_bom(tmp_path, monkeypatch):
    csv_file = tmp_path / "approval_matrix.csv"
    csv_file.write_text(
        "\ufeffminimum_amount_inr,maximum_amount_inr\n1000,5000\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(ingest, "DOCUMENTS_DIR", tmp_path)

    records = ingest.load_csv_records("approval_matrix.csv")

    assert records[0]["metadata"]["minimum_amount_inr"] == "1000"


def test_load_csv_records_rejects_missing_headers(tmp_path, monkeypatch):
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("", encoding="utf-8")

    monkeypatch.setattr(ingest, "DOCUMENTS_DIR", tmp_path)

    with pytest.raises(ValueError, match="Missing CSV headers: empty.csv"):
        ingest.load_csv_records("empty.csv")


def test_load_csv_records_returns_empty_list_for_headers_only(
    tmp_path, monkeypatch
):
    csv_file = tmp_path / "empty_records.csv"
    csv_file.write_text("name,amount\n", encoding="utf-8")

    monkeypatch.setattr(ingest, "DOCUMENTS_DIR", tmp_path)

    assert ingest.load_csv_records("empty_records.csv") == []


def test_ingest_documents_combines_records_and_embeddings(monkeypatch):
    policy_chunks = [
        {"chunk_id": "policy_1", "text": "Policy content", "metadata": {}}
    ]
    per_diem = [
        {"chunk_id": "per_diem_1", "text": "Per diem content", "metadata": {}}
    ]
    approval = [
        {"chunk_id": "approval_1", "text": "Approval content", "metadata": {}}
    ]

    monkeypatch.setattr(ingest, "load_policy_text", lambda: policy_chunks)
    monkeypatch.setattr(ingest, "load_csv_records", lambda filename: (
        per_diem if filename == "per_diem_table.csv" else approval
    ))
    monkeypatch.setattr(
        ingest,
        "generate_embeddings",
        lambda texts: [[0.1], [0.2], [0.3]],
    )

    records = ingest.ingest_documents()

    assert len(records) == 3
    assert [record["embedding"] for record in records] == [
        [0.1],
        [0.2],
        [0.3],
    ]


def test_ingest_documents_generates_embeddings_for_all_records(monkeypatch):
    captured = {}

    monkeypatch.setattr(
        ingest,
        "load_policy_text",
        lambda: [{"chunk_id": "p1", "text": "Policy", "metadata": {}}],
    )
    monkeypatch.setattr(
        ingest,
        "load_csv_records",
        lambda filename: [],
    )

    def fake_generate_embeddings(texts):
        captured["texts"] = texts
        return [[0.5, 0.6]]

    monkeypatch.setattr(ingest, "generate_embeddings", fake_generate_embeddings)

    ingest.ingest_documents()

    assert captured["texts"] == ["Policy"]
