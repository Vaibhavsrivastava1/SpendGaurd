
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models.policy_chunk import PolicyChunk
from ai.rag.embeddings import generate_embedding


def retrieve_policy(query: str, top_k: int = 5) -> list[dict]:
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20")

    # Convert the user's question into a vector.
    query_embedding = generate_embedding(query)

    # Calculate cosine distance and retrieve the closest chunks.
    distance = PolicyChunk.embedding.cosine_distance(query_embedding)

    statement = (
        select(PolicyChunk, distance.label("distance"))
        .order_by(distance)
        .limit(top_k)
    )

    db = SessionLocal()

    try:
        results = db.execute(statement).all()

        retrieved_chunks = []

        for chunk, score in results:
            retrieved_chunks.append({
                "chunk_id": chunk.chunk_id,
                "content": chunk.content,
                "metadata": chunk.metadata_json,
                "similarity": round(1 - score, 4)
            })

        return retrieved_chunks

    finally:
        db.close()


if __name__ == "__main__":
    question = "What is the hotel reimbursement limit for a G3 employee in Tier 2?"

    results = retrieve_policy(question, top_k=5)

    for result in results:
        print("\n" + "=" * 60)
        print("Chunk:", result["chunk_id"])
        print("Similarity:", result["similarity"])
        print("Source:", result["metadata"])
        print("Content:", result["content"])
