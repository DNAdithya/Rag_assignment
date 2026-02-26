"""
FastAPI Server

Provides the /api/chat endpoint for the RAG assistant.
Manages per-session conversation history and structured error responses.
Serves the React frontend in production.
"""

import logging
import os
import uuid
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.rag import RAGPipeline

# ── Logging Setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)-25s  %(message)s",
)
logger = logging.getLogger(__name__)

# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="TechCorp RAG Assistant API",
    description="Production-grade GenAI Chat Assistant with Retrieval-Augmented Generation",
    version="1.0.0",
)

# CORS - allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-Memory Session Store ───────────────────────────────────────────────────
# Maps sessionId → list of message dicts
session_histories: Dict[str, List[Dict]] = {}

# ── RAG Pipeline (singleton) ──────────────────────────────────────────────────
rag_pipeline: RAGPipeline | None = None


@app.on_event("startup")
async def startup():
    """Initialize the RAG pipeline on server startup."""
    global rag_pipeline
    logger.info("Initializing RAG Pipeline...")
    rag_pipeline = RAGPipeline()
    logger.info("Server ready!")


# ── Request / Response Models ─────────────────────────────────────────────────

class ChatRequest(BaseModel):
    sessionId: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Unique session identifier",
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User's chat message",
    )


class ChatResponse(BaseModel):
    reply: str
    tokensUsed: int
    retrievedChunks: int
    sources: list = []


class ErrorResponse(BaseModel):
    error: str
    detail: str


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process a chat message through the RAG pipeline.

    - Validates input
    - Retrieves relevant document chunks
    - Generates a grounded response
    - Maintains conversation history per session
    """
    global rag_pipeline

    if rag_pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="RAG pipeline is not initialized. Run the ingestion script first.",
        )

    session_id = request.sessionId
    user_message = request.message.strip()

    if not user_message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    logger.info(f"[Session: {session_id}] Received: '{user_message}'")

    # Get or create session history
    if session_id not in session_histories:
        session_histories[session_id] = []
        logger.info(f"[Session: {session_id}] New session created.")

    history = session_histories[session_id]

    # Process through RAG pipeline
    try:
        result = rag_pipeline.process_query(
            user_message=user_message,
            conversation_history=history,
        )
    except Exception as e:
        logger.error(f"[Session: {session_id}] RAG pipeline error: {e}")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred. Please try again.",
        )

    # Update conversation history
    history.append({"role": "user", "content": user_message})
    history.append({"role": "assistant", "content": result["reply"]})

    # Keep only last 10 messages (5 pairs)
    if len(history) > 10:
        session_histories[session_id] = history[-10:]

    logger.info(
        f"[Session: {session_id}] Response generated. "
        f"Chunks: {result['retrievedChunks']}, Tokens: {result['tokensUsed']}"
    )

    return ChatResponse(
        reply=result["reply"],
        tokensUsed=result["tokensUsed"],
        retrievedChunks=result["retrievedChunks"],
        sources=result.get("sources", []),
    )


@app.post("/api/new-session")
async def new_session():
    """Create a new chat session and return its ID."""
    session_id = str(uuid.uuid4())
    session_histories[session_id] = []
    logger.info(f"New session created: {session_id}")
    return {"sessionId": session_id}


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "rag_initialized": rag_pipeline is not None,
        "vector_store_entries": (
            len(rag_pipeline.vector_store.entries) if rag_pipeline else 0
        ),
        "active_sessions": len(session_histories),
    }


# ── Serve React Frontend (Production) ─────────────────────────────────────────
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if FRONTEND_DIR.is_dir():
    # Serve static assets (JS, CSS, images)
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")

    # Catch-all: serve index.html for any non-API route (React SPA routing)
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        """Serve the React app for all non-API routes."""
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIR / "index.html")
