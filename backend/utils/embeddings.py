"""
Gemini Embeddings API Wrapper

Generates text embeddings using Google's Gemini embedding model.
Includes retry logic and error handling.
"""

import os
import time
import logging
from typing import List, Optional

from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

logger = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────
GEMINI_API_KEY: str = os.environ["GEMINI_API_KEY"]
EMBEDDING_MODEL: str = "models/gemini-embedding-001"

genai.configure(api_key=GEMINI_API_KEY)


def generate_embedding(text: str, retries: int = 3, delay: float = 1.0) -> Optional[List[float]]:
    """
    Generate an embedding vector for a single piece of text.

    Args:
        text: The input text to embed.
        retries: Number of retry attempts on failure.
        delay: Base delay between retries (uses exponential backoff).

    Returns:
        A list of floats representing the embedding vector, or None on failure.
    """
    for attempt in range(retries):
        try:
            result = genai.embed_content(
                model=EMBEDDING_MODEL,
                content=text,
                task_type="retrieval_document",
            )
            return result["embedding"]

        except Exception as e:
            logger.warning(
                f"Embedding attempt {attempt + 1}/{retries} failed: {e}"
            )
            if attempt < retries - 1:
                sleep_time = delay * (2 ** attempt)
                logger.info(f"Retrying in {sleep_time:.1f}s...")
                time.sleep(sleep_time)
            else:
                logger.error(f"Failed to generate embedding after {retries} attempts.")
                return None


def generate_query_embedding(text: str, retries: int = 3, delay: float = 1.0) -> Optional[List[float]]:
    """
    Generate an embedding vector for a user query
    (uses 'retrieval_query' task type for optimal retrieval).

    Args:
        text: The query text to embed.
        retries: Number of retry attempts on failure.
        delay: Base delay between retries.

    Returns:
        A list of floats representing the query embedding, or None on failure.
    """
    for attempt in range(retries):
        try:
            result = genai.embed_content(
                model=EMBEDDING_MODEL,
                content=text,
                task_type="retrieval_query",
            )
            return result["embedding"]

        except Exception as e:
            logger.warning(
                f"Query embedding attempt {attempt + 1}/{retries} failed: {e}"
            )
            if attempt < retries - 1:
                sleep_time = delay * (2 ** attempt)
                logger.info(f"Retrying in {sleep_time:.1f}s...")
                time.sleep(sleep_time)
            else:
                logger.error(f"Failed to generate query embedding after {retries} attempts.")
                return None


def generate_embeddings_batch(texts: List[str], delay_between: float = 0.2) -> List[Optional[List[float]]]:
    """
    Generate embeddings for a batch of texts with rate-limit-friendly delays.

    Args:
        texts: List of texts to embed.
        delay_between: Delay in seconds between API calls.

    Returns:
        List of embedding vectors (or None for failed texts).
    """
    embeddings = []
    total = len(texts)

    for i, text in enumerate(texts):
        logger.info(f"Generating embedding {i + 1}/{total}...")
        emb = generate_embedding(text)
        embeddings.append(emb)

        if i < total - 1:
            time.sleep(delay_between)

    return embeddings
