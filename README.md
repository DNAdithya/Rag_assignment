# 🧠 TechCorp RAG Assistant

A **production-grade GenAI Chat Assistant** powered by **Retrieval-Augmented Generation (RAG)** using Google Gemini API. The assistant retrieves relevant information from a private knowledge base using embedding-based similarity search before generating grounded responses.

---

## 🏗️ Architecture

```mermaid
graph LR
    A[User Question] --> B[Generate Query Embedding]
    B --> C[Cosine Similarity Search]
    C --> D[Top 3 Relevant Chunks]
    D --> E[Construct Grounded Prompt]
    E --> F[Gemini LLM]
    F --> G[AI Response]

    H[docs.json] --> I[Chunking]
    I --> J[Generate Embeddings]
    J --> K[vector_store.json]
    K --> C
```

### RAG Workflow

1. **Ingestion (Offline):** Documents in `docs.json` are chunked (300 words, 50-word overlap), embedded via Gemini `embedding-001`, and stored in `vector_store.json`.
2. **Query Processing (Online):** User query → embedded with `retrieval_query` task type → cosine similarity against all stored vectors → top 3 chunks above threshold (0.5) selected.
3. **Augmented Generation:** Retrieved chunks + conversation history (last 5 pairs) injected into a grounded system prompt → sent to `gemini-2.0-flash` (temperature=0.2) → response returned.
4. **Fallback:** If no chunks meet the similarity threshold, a safe fallback is returned instead of hallucinated content.

---

## 🔧 Tech Stack

| Layer        | Technology                         |
|-------------|-------------------------------------|
| LLM         | Google Gemini 2.0 Flash             |
| Embeddings  | Gemini `embedding-001`              |
| Backend     | Python / FastAPI                    |
| Frontend    | React (Vite)                        |
| Vector Store| In-memory + JSON persistence        |
| Similarity  | Cosine similarity (NumPy)           |

---

## 📁 Project Structure

```
Rag_assignment/
├── backend/
│   ├── data/
│   │   ├── docs.json              # Knowledge base (10 documents)
│   │   └── vector_store.json      # Embeddings (generated)
│   ├── scripts/
│   │   └── ingest.py              # Embedding generation script
│   ├── utils/
│   │   ├── chunker.py             # Document chunking (300w + 50w overlap)
│   │   ├── embeddings.py          # Gemini embedding API wrapper
│   │   └── vector_store.py        # Vector store + cosine similarity
│   ├── rag.py                     # RAG pipeline
│   ├── server.py                  # FastAPI server
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatWindow.jsx
│   │   │   ├── MessageBubble.jsx
│   │   │   └── ChatInput.jsx
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   ├── index.html
│   └── vite.config.js
├── .env                           # API keys (git-ignored)
├── .env.example                   # Template for required env vars
├── .gitignore
└── README.md
```

---

## 🚀 Setup & Run

### Prerequisites
- Python 3.9+
- Node.js 18+
- Google Gemini API Key

### 1. Configure Environment Variables

```bash
cd Rag_assignment
cp .env.example .env
```

Open `.env` and add your Gemini API key (get one at https://aistudio.google.com/apikey):

```env
GEMINI_API_KEY=your-gemini-api-key-here
```

### 2. Install Backend Dependencies

```bash
pip install -r backend/requirements.txt
```

### 3. Run Ingestion (Generate Embeddings)

```bash
python -m backend.scripts.ingest
```

This creates `backend/data/vector_store.json` with all document embeddings.

### 4. Start Backend Server

```bash
python -m uvicorn backend.server:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

### 6. Open the App

Navigate to `http://localhost:5173` in your browser.

---

## 📡 API Reference

### `POST /api/chat`

**Request:**
```json
{
  "sessionId": "session_abc123",
  "message": "How can I reset my password?"
}
```

**Response:**
```json
{
  "reply": "Users can reset their password by navigating to Settings > Security...",
  "tokensUsed": 245,
  "retrievedChunks": 3,
  "sources": [
    { "title": "Password Reset", "score": 0.92 }
  ]
}
```

### `POST /api/new-session`
Returns a new `sessionId`.

### `GET /api/health`
Returns server health status and vector store info.

---

## 🎨 Embedding Strategy

- **Model:** Gemini `embedding-001`
- **Document embeddings:** Use `retrieval_document` task type
- **Query embeddings:** Use `retrieval_query` task type (optimized for asymmetric search)
- **Chunking:** ~300 words per chunk with 50-word overlap to preserve context boundaries
- **Preprocessing:** Document title prepended to each chunk for better semantic signal

## 🔍 Similarity Search

- **Algorithm:** Cosine similarity via NumPy
- **Top-K:** Returns top 3 most similar chunks
- **Threshold:** 0.5 minimum similarity — chunks below this are filtered out
- **Fallback:** If zero chunks pass the threshold, a safe "I don't know" response is returned

## 💬 Prompt Design

The system prompt enforces grounding:
1. **Context injection:** Top retrieved chunks with source titles and relevance scores
2. **History inclusion:** Last 5 message pairs for conversational context
3. **Strict rules:** "Answer using ONLY the context provided. If you don't know, say you don't know."
4. **Temperature:** Set to 0.2 for deterministic, factual responses

---

## ⚙️ Error Handling

| Scenario             | Behavior                                      |
|----------------------|-----------------------------------------------|
| API key invalid      | Retry with exponential backoff, then error msg |
| Embedding failure    | Skip chunk / return technical error            |
| LLM timeout          | Return friendly error message                  |
| Rate limit exceeded  | Exponential backoff (2x delay per retry)       |
| No relevant docs     | Return fallback "I don't know" response        |
| Empty message        | 400 validation error                           |

---

## 📊 Features Checklist

- [x] Document knowledge base (10 documents)
- [x] Document chunking with overlap
- [x] Embedding generation via Gemini API
- [x] Vector storage with JSON persistence
- [x] Cosine similarity search with threshold
- [x] RAG pipeline (retrieve → augment → generate)
- [x] Conversation history (last 5 pairs)
- [x] LLM integration with controlled temperature
- [x] Token usage tracking
- [x] Structured API with validation
- [x] Chat UI with message display
- [x] Loading state / typing indicator
- [x] Session management (localStorage)
- [x] New Chat button
- [x] Markdown rendering
- [x] Source attribution badges
- [x] Error handling & fallback responses
- [x] Dark mode premium design
