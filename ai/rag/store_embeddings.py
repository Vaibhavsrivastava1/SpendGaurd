
from sqlalchemy.dialects.postgresql import insert

from backend.database import SessionLocal
from backend.models.policy_chunk import PolicyChunk
from ai.rag.ingest import ingest_documents


def store_embeddings():
    records = ingest_documents()

    if not records:
        print("No records found to store.")
        return

    db = SessionLocal()

    try:
        stored_count = 0

        for record in records:
            statement = insert(PolicyChunk).values(
                chunk_id=record["chunk_id"],
                content=record["text"],
                embedding=record["embedding"],
                metadata_json=record["metadata"]
            )

            # Update existing chunks instead of inserting duplicates.
            statement = statement.on_conflict_do_update(
                index_elements=["chunk_id"],
                set_={
                    "content": statement.excluded.content,
                    "embedding": statement.excluded.embedding,
                    "metadata_json": statement.excluded.metadata_json
                }
            )

            db.execute(statement)
            stored_count += 1

        db.commit()

        print(f"Successfully stored {stored_count} policy records.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    store_embeddings()
