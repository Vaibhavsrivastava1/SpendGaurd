
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_document(
    text: str,
    document_name: str,
    page: int,
    section: str = "General",
    chunk_size: int = 800,
    chunk_overlap: int = 150
) -> list[dict]:

    if not text or not text.strip():
        return []

    if chunk_overlap >= chunk_size:
        raise ValueError("Chunk overlap must be smaller than chunk size")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len
    )

    text_chunks = splitter.split_text(text)

    chunks = []

    for index, chunk_text in enumerate(text_chunks, start=1):
        chunks.append({
            "chunk_id": f"{document_name}_{page}_{index}",
            "text": chunk_text,
            "metadata": {
                "document": document_name,
                "page": page,
                "section": section,
                "chunk_index": index
            }
        })

    return chunks

