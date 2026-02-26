"""
Ingestion Script

Reads docs.json, chunks the documents, generates embeddings via Gemini,
and saves everything to vector_store.json.

Usage:
    cd Rag_assignment
    python -m backend.scripts.ingest
"""

import json
import os
import sys
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger(__name__)

# Resolve paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DOCS_PATH = os.path.join(DATA_DIR, "docs.json")

# Add project root to path so imports work
PROJECT_ROOT = os.path.dirname(BASE_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.utils.chunker import chunk_documents
from backend.utils.embeddings import generate_embeddings_batch
from backend.utils.vector_store import VectorStore


def main():
    """Run the full ingestion pipeline."""

    # 1. Load documents
    logger.info(f"Loading documents from {DOCS_PATH}...")
    if not os.path.exists(DOCS_PATH):
        logger.error(f"docs.json not found at {DOCS_PATH}")
        sys.exit(1)

    with open(DOCS_PATH, "r", encoding="utf-8") as f:
        documents = json.load(f)

    logger.info(f"Loaded {len(documents)} documents.")

    # 2. Chunk documents
    logger.info("Chunking documents...")
    chunks = chunk_documents(documents)
    logger.info(f"Created {len(chunks)} chunks from {len(documents)} documents.")

    for chunk in chunks:
        logger.info(
            f"  {chunk['chunk_id']}: [{chunk['title']}] "
            f"chunk {chunk['chunk_index']+1}/{chunk['total_chunks']} "
            f"({len(chunk['content'].split())} words)"
        )

    # 3. Generate embeddings
    logger.info("Generating embeddings via Gemini API...")
    texts = [chunk["content"] for chunk in chunks]
    embeddings = generate_embeddings_batch(texts, delay_between=0.3)

    # Check for failures
    failed = sum(1 for e in embeddings if e is None)
    if failed > 0:
        logger.warning(f"{failed}/{len(embeddings)} embeddings failed to generate.")

    # 4. Store in vector store
    logger.info("Saving to vector store...")
    store = VectorStore()
    store.clear()

    for chunk, embedding in zip(chunks, embeddings):
        if embedding is not None:
            store.add_entry(chunk, embedding)
        else:
            logger.warning(f"Skipping chunk {chunk['chunk_id']} (no embedding).")

    store.save()

    logger.info("=" * 60)
    logger.info(f"Ingestion complete!")
    logger.info(f"  Documents processed: {len(documents)}")
    logger.info(f"  Chunks created:      {len(chunks)}")
    logger.info(f"  Embeddings stored:   {len(store.entries)}")
    logger.info(f"  Vector store path:   {store.store_path}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
