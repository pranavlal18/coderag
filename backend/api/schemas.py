"""
schemas.py — Pydantic models for all FastAPI request and response bodies.

Defines the exact shape of every message between frontend and backend.
Both sides must agree on these shapes — changing one requires changing the other.
"""

from pydantic import BaseModel


# ── /index endpoint ───────────────────────────────────────────────

class IndexRequest(BaseModel):
    owner:  str              # GitHub username or org, e.g. "karpathy"
    repo:   str              # Repository name, e.g. "minGPT"
    branch: str | None = None  # Branch to index


class IndexResponse(BaseModel):
    status:        str   # "success" or "error"
    message:       str   # human-readable status
    nodes_indexed: int   # how many chunks were stored
    repo_id: str


# ── /chat endpoint ────────────────────────────────────────────────

class ChatRequest(BaseModel):
    repo_id: str
    question: str
    session_id: str


class SourceNode(BaseModel):
    file_path:     str   # e.g. "mingpt/model.py"
    file_name:     str   # e.g. "model.py"
    url:           str   # direct GitHub link
    start_line:    str   # e.g. "47"
    end_line:      str   # e.g. "89"
    class_name:    str   # e.g. "CausalSelfAttention" (empty if not applicable)
    function_name: str   # e.g. "forward" (empty if not applicable)
    score:         float # reranker confidence score


class ChatResponse(BaseModel):
    answer:  str              # the LLM's answer
    sources: list[SourceNode] # chunks that were used to generate the answer