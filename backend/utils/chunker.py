"""
Document Chunking Utility

Splits documents into overlapping chunks of approximately 300 words
for optimal embedding generation and retrieval.
"""

from typing import List, Dict


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    """
    Split text into overlapping chunks based on word count.

    Args:
        text: The input text to chunk.
        chunk_size: Target number of words per chunk.
        overlap: Number of overlapping words between consecutive chunks.

    Returns:
        A list of text chunks.
    """
    words = text.split()

    if len(words) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)

        if end >= len(words):
            break

        start += chunk_size - overlap

    return chunks


def chunk_documents(documents: List[Dict]) -> List[Dict]:
    """
    Process a list of documents, chunking each one and preserving metadata.

    Args:
        documents: List of document dicts with 'id', 'title', and 'content' keys.

    Returns:
        A list of chunk dicts with 'chunk_id', 'doc_id', 'title', 'content' keys.
    """
    all_chunks = []
    chunk_counter = 0

    for doc in documents:
        doc_id = doc.get("id", "unknown")
        title = doc.get("title", "Untitled")
        content = doc.get("content", "")

        # Prepend title to content for better context in each chunk
        full_text = f"{title}: {content}"

        chunks = chunk_text(full_text)

        for i, chunk in enumerate(chunks):
            all_chunks.append({
                "chunk_id": f"chunk_{chunk_counter}",
                "doc_id": doc_id,
                "title": title,
                "content": chunk,
                "chunk_index": i,
                "total_chunks": len(chunks),
            })
            chunk_counter += 1

    return all_chunks
