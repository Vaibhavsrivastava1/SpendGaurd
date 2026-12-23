
from sentence_transformers import SentenceTransformer

# Local embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Load the model once
model = SentenceTransformer(MODEL_NAME)


def generate_embedding(text: str) -> list[float]:
    """Convert a single text into a 384-dimensional vector."""
    if not text or not text.strip():
        raise ValueError("Text cannot be empty")

    embedding = model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Convert multiple text chunks into vectors."""
    if not texts:
        return []

    if any(not text or not text.strip() for text in texts):
        raise ValueError("Texts cannot contain empty values")

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=32,
        show_progress_bar=True
    )

    return embeddings.tolist()
