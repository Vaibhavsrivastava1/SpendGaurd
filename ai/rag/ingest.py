
import csv
from pathlib import Path

from ai.rag.loader import load_document
from ai.rag.chunking import split_document
from ai.rag.embeddings import generate_embeddings


DOCUMENTS_DIR = Path(__file__).parent / "documents"


def load_policy_text():
    """Load and chunk the travel and expense policy."""

    file_path = DOCUMENTS_DIR / "travel_expense_policy.txt"

    pages = load_document(str(file_path))
    all_chunks = []

    for page in pages:
        metadata = page["metadata"]

        chunks = split_document(
            text=page["text"],
            document_name=metadata["document"],
            page=metadata["page"],
            section="Travel and Expense Policy"
        )

        all_chunks.extend(chunks)

    return all_chunks



def load_csv_records(filename: str) -> list[dict]:
    file_path = DOCUMENTS_DIR / filename

    records = []

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"Missing CSV headers: {filename}")

        for row_number, row in enumerate(reader, start=1):
            # Remove whitespace from headers and values.
            row = {
                key.strip(): value.strip()
                for key, value in row.items()
                if key is not None and value is not None
            }

            text = "; ".join(
                f"{key}: {value}" for key, value in row.items()
            )

            records.append({
                "chunk_id": f"{Path(filename).stem}_row_{row_number}",
                "text": text,
                "metadata": {
                    "document": filename,
                    "record_id": f"row_{row_number}",
                    "row_number": row_number,
                    "section": Path(filename).stem,
                    **row
                }
            })

    return records




def ingest_documents():
    """Load, chunk and embed all policy sources."""

    print("Loading travel and expense policy...")
    policy_chunks = load_policy_text()

    print("Loading per-diem table...")
    per_diem_records = load_csv_records("per_diem_table.csv")

    print("Loading approval matrix...")
    approval_records = load_csv_records("approval_matrix.csv")

    all_records = (
        policy_chunks
        + per_diem_records
        + approval_records
    )

    print(f"\nTotal records: {len(all_records)}")
    print("Generating embeddings...")

    texts = [record["text"] for record in all_records]
    vectors = generate_embeddings(texts)

    for record, vector in zip(all_records, vectors):
        record["embedding"] = vector

    print("Embedding generation completed.")

    return all_records


if __name__ == "__main__":
    records = ingest_documents()

    print("\n--- Ingestion Summary ---")
    print("Total records:", len(records))
    print("Embedding dimensions:", len(records[0]["embedding"]))

    for record in records[:3]:
        print("\nChunk ID:", record["chunk_id"])
        print("Text:", record["text"][:150])
        print("Source:", record["metadata"]["document"])
