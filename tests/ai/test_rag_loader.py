from types import SimpleNamespace

import pytest

from ai.rag import loader


def test_load_txt_successfully(tmp_path):
    file_path = tmp_path / "policy.txt"
    file_path.write_text("  Travel expenses must follow company policy.  ", encoding="utf-8")

    documents = loader.load_txt(str(file_path))

    assert len(documents) == 1
    assert documents[0]["text"] == "Travel expenses must follow company policy."
    assert documents[0]["metadata"] == {
        "document": "policy.txt",
        "page": 1,
    }


def test_load_txt_returns_empty_for_blank_file(tmp_path):
    file_path = tmp_path / "empty.txt"
    file_path.write_text("   \n  ", encoding="utf-8")

    assert loader.load_txt(str(file_path)) == []


def test_load_txt_missing_file_raises_error(tmp_path):
    file_path = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError, match="File not found"):
        loader.load_txt(str(file_path))


def test_load_pdf_extracts_text_and_preserves_page_numbers(tmp_path, monkeypatch):
    file_path = tmp_path / "policy.pdf"
    file_path.touch()

    fake_pages = [
        SimpleNamespace(extract_text=lambda: " First page content "),
        SimpleNamespace(extract_text=lambda: "   "),
        SimpleNamespace(extract_text=lambda: " Third page content "),
    ]

    monkeypatch.setattr(
        loader,
        "PdfReader",
        lambda path: SimpleNamespace(pages=fake_pages),
    )

    documents = loader.load_pdf(str(file_path))

    assert len(documents) == 2
    assert documents[0] == {
        "text": "First page content",
        "metadata": {"document": "policy.pdf", "page": 1},
    }
    assert documents[1] == {
        "text": "Third page content",
        "metadata": {"document": "policy.pdf", "page": 3},
    }


def test_load_pdf_missing_file_raises_error(tmp_path):
    file_path = tmp_path / "missing.pdf"

    with pytest.raises(FileNotFoundError, match="File not found"):
        loader.load_pdf(str(file_path))


def test_load_document_supports_pdf_case_insensitively(tmp_path, monkeypatch):
    file_path = tmp_path / "policy.PDF"
    file_path.touch()

    expected = [{"text": "PDF content", "metadata": {"page": 1}}]

    monkeypatch.setattr(loader, "load_pdf", lambda path: expected)

    assert loader.load_document(str(file_path)) == expected


def test_load_document_supports_txt(tmp_path, monkeypatch):
    file_path = tmp_path / "policy.txt"
    file_path.touch()

    expected = [{"text": "TXT content", "metadata": {"page": 1}}]

    monkeypatch.setattr(loader, "load_txt", lambda path: expected)

    assert loader.load_document(str(file_path)) == expected


def test_load_document_rejects_unsupported_format(tmp_path):
    file_path = tmp_path / "policy.docx"
    file_path.touch()

    with pytest.raises(ValueError, match="Unsupported file format"):
        loader.load_document(str(file_path))

        

