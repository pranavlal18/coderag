"""
main.py — FastAPI application entry point.

Multi-repo architecture:
    - server starts empty
    - repositories are indexed dynamically via POST /index
    - each repo gets:
        * isolated Chroma collection
        * isolated retriever
        * isolated LangGraph graph
        * isolated chat sessions

Run with:
    uvicorn backend.api.main:app --reload --host localhost --port 8000
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import chat as chat_router
from backend.api.routes import index as index_router

from backend.retrieval.embeddings import get_embed_model
from backend.retrieval.reranker import get_reranker


# shared runtime state
#
# app_state = {
#     "repos": {
#         repo_id: {
#             "retriever": ...,
#             "graph": ...,
#             "nodes": ...,
#         }
#     }
# }
#
app_state: dict = {
    "repos": {}
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs on startup and shutdown."""

    # ── Startup ───────────────────────────────────────────────────
    print("\nStarting CodeRAG server...")

    # warm up models (downloads on first run, cache on subsequent)
    get_embed_model()
    get_reranker()

    print(
        "CodeRAG server ready. "
        "Use POST /index to load repositories."
    )

    yield

    # ── Shutdown ──────────────────────────────────────────────────
    print("Shutting down CodeRAG server.")


# ── App setup ─────────────────────────────────────────────────────
app = FastAPI(
    title="CodeRAG",
    description="Conversational Q&A over GitHub codebases",
    version="2.0.0",
    lifespan=lifespan,
)


# allow frontend/browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Middleware ────────────────────────────────────────────────────
# inject shared runtime state into requests

@app.middleware("http")
async def inject_state(request: Request, call_next):
    request.state.app_state = app_state
    return await call_next(request)


# ── Routers ───────────────────────────────────────────────────────
app.include_router(chat_router.router)
app.include_router(index_router.router)


# ── Health endpoint ───────────────────────────────────────────────
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "repos_loaded": len(app_state["repos"]),
        "repo_ids": list(app_state["repos"].keys()),
    }
