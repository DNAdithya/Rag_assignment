"""
RAG Pipeline

Orchestrates the full Retrieval-Augmented Generation flow:
1. Embed the user query
2. Retrieve top-k relevant chunks via similarity search
3. Construct a grounded prompt with context + conversation history
4. Call Gemini LLM and return the response
"""

import os
import logging
from typing import List, Dict, Optional

from dotenv import load_dotenv
import google.generativeai as genai

from backend.utils.embeddings import generate_query_embedding
from backend.utils.vector_store import VectorStore

load_dotenv()

logger = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────
GEMINI_API_KEY: str = os.environ["GEMINI_API_KEY"]
LLM_MODEL: str = "gemini-2.0-flash"
TEMPERATURE: float = 0.2
TOP_K_CHUNKS: int = 3
SIMILARITY_THRESHOLD: float = 0.5
MAX_HISTORY_PAIRS: int = 5

genai.configure(api_key=GEMINI_API_KEY)

# System prompt template
SYSTEM_PROMPT = """You are a helpful and knowledgeable TechCorp support assistant.
Your job is to answer user questions accurately using ONLY the context provided below.

RULES:
1. Base your answer ONLY on the provided context. Do not make up information.
2. If the context does not contain enough information to answer the question, clearly state:
   "I don't have enough information in my knowledge base to answer that question."
3. Be concise, professional, and helpful.
4. If the question is about multiple topics, address each one using the relevant context.
5. Use bullet points or numbered lists for step-by-step instructions.
6. Reference the relevant document title when appropriate.

CONTEXT:
{context}

CONVERSATION HISTORY:
{history}
"""

FALLBACK_RESPONSE = (
    "I'm sorry, I don't have enough information in my knowledge base to answer "
    "that question accurately. Could you please rephrase your question or ask "
    "about one of our available topics: Password Reset, Refund Policy, Shipping, "
    "Account Deletion, Billing, Technical Support, Privacy Policy, Employee "
    "Onboarding, Product Warranty, or API Usage?"
)


class RAGPipeline:
    """Full RAG pipeline: retrieve → augment → generate."""

    def __init__(self):
        self.vector_store = VectorStore()
        self.model = genai.GenerativeModel(
            LLM_MODEL,
            generation_config=genai.GenerationConfig(
                temperature=TEMPERATURE,
                max_output_tokens=1024,
            ),
        )
        logger.info(
            f"RAG Pipeline initialized. "
            f"Vector store has {len(self.vector_store.entries)} entries."
        )

    def _format_context(self, chunks: List[Dict]) -> str:
        """Format retrieved chunks into a context string."""
        if not chunks:
            return "No relevant context found."

        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(
                f"{i}. [Source: {chunk['title']}] (Relevance: {chunk['score']:.2f})\n"
                f"   {chunk['content']}"
            )
        return "\n\n".join(context_parts)

    def _format_history(self, history: List[Dict]) -> str:
        """Format conversation history into a string."""
        if not history:
            return "No previous conversation."

        # Keep only the last N message pairs
        recent = history[-(MAX_HISTORY_PAIRS * 2):]

        parts = []
        for msg in recent:
            role = msg.get("role", "user").upper()
            content = msg.get("content", "")
            parts.append(f"{role}: {content}")

        return "\n".join(parts)

    def process_query(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict]] = None,
    ) -> Dict:
        """
        Process a user query through the full RAG pipeline.

        Args:
            user_message: The user's question.
            conversation_history: List of previous message dicts.

        Returns:
            Dict with 'reply', 'tokensUsed', 'retrievedChunks', 'sources'.
        """
        if conversation_history is None:
            conversation_history = []

        # ── Step 1: Generate query embedding ──────────────────────────────
        logger.info(f"Processing query: '{user_message}'")
        query_embedding = generate_query_embedding(user_message)

        if query_embedding is None:
            logger.error("Failed to generate query embedding.")
            return {
                "reply": "I'm experiencing a technical issue. Please try again later.",
                "tokensUsed": 0,
                "retrievedChunks": 0,
                "sources": [],
            }

        # ── Step 2: Retrieve relevant chunks ──────────────────────────────
        logger.info("Searching vector store...")
        retrieved_chunks = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=TOP_K_CHUNKS,
            threshold=SIMILARITY_THRESHOLD,
        )

        logger.info(f"Retrieved {len(retrieved_chunks)} chunks above threshold.")

        # ── Step 3: Handle no relevant chunks ─────────────────────────────
        if not retrieved_chunks:
            logger.info("No relevant chunks found. Returning fallback.")
            return {
                "reply": FALLBACK_RESPONSE,
                "tokensUsed": 0,
                "retrievedChunks": 0,
                "sources": [],
            }

        # ── Step 4: Construct augmented prompt ────────────────────────────
        context_str = self._format_context(retrieved_chunks)
        history_str = self._format_history(conversation_history)

        system_prompt = SYSTEM_PROMPT.format(
            context=context_str,
            history=history_str,
        )

        # ── Step 5: Call LLM ──────────────────────────────────────────────
        try:
            logger.info("Calling Gemini LLM...")
            response = self.model.generate_content(
                [system_prompt, f"USER QUESTION: {user_message}\n\nANSWER:"]
            )

            reply = response.text

            # Extract token usage
            tokens_used = 0
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens_used = (
                    getattr(response.usage_metadata, "total_token_count", 0)
                    or 0
                )

            logger.info(f"LLM response generated. Tokens used: {tokens_used}")

            sources = [
                {"title": c["title"], "score": c["score"]}
                for c in retrieved_chunks
            ]

            return {
                "reply": reply,
                "tokensUsed": tokens_used,
                "retrievedChunks": len(retrieved_chunks),
                "sources": sources,
            }

        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            return {
                "reply": (
                    "I encountered an error while generating a response. "
                    "Please try again in a moment."
                ),
                "tokensUsed": 0,
                "retrievedChunks": len(retrieved_chunks),
                "sources": [],
            }
