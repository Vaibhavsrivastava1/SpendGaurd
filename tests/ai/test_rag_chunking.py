
import pytest

from ai.rag.chunking import split_document


def test_empty_document_returns_empty_list():
    assert split_document("", "policy.pdf", 1) == []


def test_whitespace_document_returns_empty_list():
    assert split_document("   \n  ", "policy.pdf", 1) == []


def test_small_document_creates_single_chunk():
    text = "Employees must follow the travel reimbursement policy."

    chunks = split_document(
        text=text,
        document_name="travel_policy.pdf",
        page=1,
    )

    assert len(chunks) == 1
    assert chunks[0]["text"] == text


def test_chunk_id_and_metadata_are_preserved():
    chunks = split_document(
        text="Hotel expenses must follow company policy.",
        document_name="travel_policy.pdf",
        page=4,
        section="Hotel Expenses",
    )

    assert chunks[0]["chunk_id"] == "travel_policy.pdf_4_1"
    assert chunks[0]["metadata"] == {
        "document": "travel_policy.pdf",
        "page": 4,
        "section": "Hotel Expenses",
        "chunk_index": 1,
    }


def test_large_document_is_split_into_multiple_chunks():
    text = " ".join(
        f"Policy sentence number {i} contains reimbursement information."
        for i in range(100)
    )

    chunks = split_document(
        text=text,
        document_name="policy.pdf",
        page=2,
        chunk_size=200,
        chunk_overlap=30,
    )

    assert len(chunks) > 1
    assert all(len(chunk["text"]) <= 200 for chunk in chunks)


def test_chunk_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(
        ValueError,
        match="Chunk overlap must be smaller than chunk size",
    ):
        split_document(
            text="Some policy information.",
            document_name="policy.pdf",
            page=1,
            chunk_size=100,
            chunk_overlap=100,
        )


def test_chunk_indexes_are_sequential():
    text = " ".join(
        f"Expense policy sentence {i}."
        for i in range(50)
    )

    chunks = split_document(
        text=text,
        document_name="policy.pdf",
        page=3,
        chunk_size=100,
        chunk_overlap=20,
    )

    indexes = [
        chunk["metadata"]["chunk_index"]
        for chunk in chunks
    ]

    assert indexes == list(range(1, len(chunks) + 1))
