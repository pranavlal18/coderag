# CodeRAG

CodeRAG is an AI-powered Retrieval-Augmented Generation (RAG) system for GitHub repositories that enables conversational querying and understanding of codebases.

The system indexes source code from GitHub repositories, stores semantic embeddings in ChromaDB, retrieves relevant code chunks using vector similarity + reranking, and generates context-aware answers using LLMs.

---

## Features

- GitHub repository ingestion
- AST-aware Python code chunking
- Semantic code retrieval using embeddings
- Cross-encoder reranking
- Conversational code Q&A
- Repo-specific indexing
- LangGraph-based workflow orchestration
- FastAPI backend
- ChromaDB vector storage
- Multi-turn conversational memory
- Metadata-aware source citations

---

## Tech Stack

### Backend
- FastAPI
- LangGraph
- LlamaIndex
- ChromaDB
- Sentence Transformers
- Groq API

### Retrieval Pipeline
- BAAI/bge-small-en-v1.5 (Embeddings)
- cross-encoder/ms-marco-MiniLM-L-6-v2 (Reranker)

### Frontend
- HTML
- CSS
- JavaScript

---

## Architecture

```text
GitHub Repo
    ↓
Repository Ingestion
    ↓
Code Chunking
    ↓
Embedding Generation
    ↓
ChromaDB Vector Storage
    ↓
Retriever + Reranker
    ↓
LangGraph Workflow
    ↓
LLM Response Generation
```
````md
## Project Structure

```text
coderag/
│
├── backend/
│   ├── api/
│   │   ├── routes/
│   │   ├── main.py
│   │   ├── schemas.py
│   │   └── config.py
│   │
│   ├── graph/
│   │   ├── builder.py
│   │   ├── nodes.py
│   │   ├── edges.py
│   │   └── state.py
│   │
│   ├── ingestion/
│   │   ├── github_reader.py
│   │   ├── chunker.py
│   │   ├── enricher.py
│   │   └── pipeline.py
│   │
│   └── retrieval/
│       ├── embeddings.py
│       ├── retriever.py
│       ├── reranker.py
│       └── vectorstore.py
│
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── style.css
│
├── scripts/
├── storage/
├── tests/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
````

---

## How It Works

1. User provides a GitHub repository.
2. Repository files are ingested and filtered.
3. Source code is chunked into semantic nodes.
4. Embeddings are generated and stored in ChromaDB.
5. User asks questions about the repository.
6. Relevant chunks are retrieved and reranked.
7. The LLM generates grounded answers using retrieved context.

---

## Installation

### Clone the Repository

```bash
git clone <your-repo-url>
cd coderag
```

---

### Create Virtual Environment

```bash
python -m venv venv
```

---

### Activate Virtual Environment

#### Windows

```bash
venv\Scripts\activate
```

#### Linux / Mac

```bash
source venv/bin/activate
```

---

### Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file:

```env
GITHUB_TOKEN=your_github_token
GROQ_API_KEY=your_groq_api_key
```

---

## Run the Backend

```bash
uvicorn backend.api.main:app --reload
```

---

## Open Frontend

Open:

```text
frontend/index.html
```

