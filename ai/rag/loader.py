
from pathlib import Path
from pypdf import PdfReader


def load_pdf(file_path: str) -> list[dict]:
    """Extract text from a PDF, preserving page numbers."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    reader = PdfReader(str(path))
    documents = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if not text.strip():
            continue

        documents.append({
            "text": text.strip(),
            "metadata": {
                "document": path.name,
                "page": page_number
            }
        })

    return documents


def load_txt(file_path: str) -> list[dict]:
    """Load a text file as a single document."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    text = path.read_text(encoding="utf-8")

    if not text.strip():
        return []

    return [{
        "text": text.strip(),
        "metadata": {
            "document": path.name,
            "page": 1
        }
    }]


def load_document(file_path: str) -> list[dict]:
    """Select the correct loader based on file extension."""

    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        return load_pdf(file_path)

    if extension == ".txt":
        return load_txt(file_path)

    raise ValueError(f"Unsupported file format: {extension}")
