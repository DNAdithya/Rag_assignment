"""
Vector Store with Cosine Similarity Search

In-memory vector store backed by JSON persistence.
Supports adding vectors, saving/loading, and similarity search.
"""

import json
import logging
import os
from typing import List, Dict, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# Path to the persisted vector store
VECTOR_STORE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "vector_store.json"
)


class VectorStore:
    """In-memory vector store with JSON persistence and cosine similarity search."""

    def __init__(self, store_path: str = VECTOR_STORE_PATH):
        self.store_path = store_path
        self.entries: List[Dict] = []
        self._load()

    # ── Persistence ────────────────────────────────────────────────────────

    def _load(self) -> None:
        """Load vector store from disk if the file exists."""
        if os.path.exists(self.store_path):
            try:
                with open(self.store_path, "r", encoding="utf-8") as f:
                    self.entries = json.load(f)
                logger.info(f"Loaded {len(self.entries)} entries from vector store.")
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Failed to load vector store: {e}. Starting fresh.")
                self.entries = []
        else:
            logger.info("No existing vector store found. Starting fresh.")
            self.entries = []

    def save(self) -> None:
        """Persist the vector store to disk."""
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        with open(self.store_path, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, indent=2)
        logger.info(f"Saved {len(self.entries)} entries to vector store.")

    # ── CRUD ───────────────────────────────────────────────────────────────

    def add_entry(self, chunk: Dict, embedding: List[float]) -> None:
        """
        Add a document chunk and its embedding to the store.

        Args:
            chunk: Dict with 'chunk_id', 'doc_id', 'title', 'content', etc.
            embedding: The embedding vector as a list of floats.
        """
        self.entries.append({
            "chunk_id": chunk["chunk_id"],
            "doc_id": chunk["doc_id"],
            "title": chunk["title"],
            "content": chunk["content"],
            "chunk_index": chunk.get("chunk_index", 0),
            "total_chunks": chunk.get("total_chunks", 1),
            "embedding": embedding,
        })

    def clear(self) -> None:
        """Remove all entries from the store."""
        self.entries = []

    # ── Similarity Search ──────────────────────────────────────────────────

    @staticmethod
    def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        """
        Compute cosine similarity between two vectors.

        Args:
            vec_a: First vector.
            vec_b: Second vector.

        Returns:
            Cosine similarity score between -1 and 1.
        """
        a = np.array(vec_a, dtype=np.float64)
        b = np.array(vec_b, dtype=np.float64)

        dot = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return float(dot / (norm_a * norm_b))

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 3,
        threshold: float = 0.5,
    ) -> List[Dict]:
        """
        Find the top-k most similar chunks to the query embedding.

        Args:
            query_embedding: The query embedding vector.
            top_k: Number of top results to return.
            threshold: Minimum similarity score to include a result.

        Returns:
            List of dicts with chunk info and similarity 'score', sorted by
            descending score. Only includes results above the threshold.
        """
        if not self.entries:
            logger.warning("Vector store is empty. No results to return.")
            return []

        scored_results: List[Tuple[float, Dict]] = []

        for entry in self.entries:
            score = self.cosine_similarity(query_embedding, entry["embedding"])
            scored_results.append((score, entry))

        # Sort by descending similarity score
        scored_results.sort(key=lambda x: x[0], reverse=True)

        # Filter by threshold and take top-k
        results = []
        for score, entry in scored_results[:top_k]:
            if score >= threshold:
                results.append({
                    "chunk_id": entry["chunk_id"],
                    "doc_id": entry["doc_id"],
                    "title": entry["title"],
                    "content": entry["content"],
                    "score": round(score, 4),
                })
                logger.info(
                    f"  Match: [{entry['title']}] score={score:.4f}"
                )
            else:
                logger.info(
                    f"  Below threshold: [{entry['title']}] score={score:.4f}"
                )

        return results
