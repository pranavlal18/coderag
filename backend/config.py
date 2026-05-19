"""
config.py — single source of truth for all project settings.

Every other file imports from here.
No hardcoded values anywhere else in the project.
Change a setting here and it propagates everywhere.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env ─────────────────────────────────────────────────────
# Looks for .env in the project root (one level above this file)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _require(key: str) -> str:
    """Read a required env variable. Fail loud if missing."""
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Missing required environment variable: {key}\n"
            f"Copy .env.example to .env and fill in your values."
        )
    return value


def _optional(key: str, default: str) -> str:
    """Read an optional env variable, return default if missing."""
    return os.getenv(key, default)


# ── API keys (required — fail immediately if missing) ─────────────
GITHUB_TOKEN: str = _require("GITHUB_TOKEN")
GROQ_API_KEY: str = _require("GROQ_API_KEY")

# ── Storage ───────────────────────────────────────────────────────
CHROMA_PATH: Path = BASE_DIR / _optional("CHROMA_PATH", "storage/chroma_db")
CHROMA_COLLECTION: str = "coderag"

# ── Embedding model ───────────────────────────────────────────────
# all-MiniLM-L6-v2  → fast, good general purpose
# microsoft/codebert-base → slower, better for code (swap in Phase 3)
EMBEDDING_MODEL: str = _optional(
    "EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5"
)

# ── Reranker model ────────────────────────────────────────────────
RERANKER_MODEL: str = _optional(
    "RERANKER_MODEL",
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

# ── LLM ───────────────────────────────────────────────────────────
# llama3-8b-8192  → faster, good for most questions
# llama3-70b-8192 → slower, better for complex synthesis
LLM_MODEL: str = _optional("LLM_MODEL", "llama-3.1-8b-instant")

# ── Retrieval settings ────────────────────────────────────────────
# How many chunks hybrid search retrieves before reranking
RETRIEVAL_TOP_K: int = int(_optional("RETRIEVAL_TOP_K", "8"))

# How many chunks survive reranking and reach the LLM
RERANK_TOP_N: int = int(_optional("RERANK_TOP_N", "2"))

# How many query variants multi-query generates per question
NUM_QUERIES: int = int(_optional("NUM_QUERIES", "3"))

# ── Chunking settings ─────────────────────────────────────────────
# CodeSplitter: lines per chunk and overlap for Python files
CODE_CHUNK_LINES: int = 40
CODE_CHUNK_OVERLAP: int = 10
CODE_MAX_CHARS: int = 1000

# ── Ingestion filters ─────────────────────────────────────────────
# Only these file extensions are ingested from the repo
ALLOWED_EXTENSIONS: list[str] = [
    # python
    ".py",

    # docs
    ".md",
    ".rst",
    ".txt",

    # frontend
    ".js",
    ".jsx",
    ".ts",
    ".tsx",

    # configs
    ".json",
    ".yaml",
    ".yml",

    # styles
    ".css",

    # backend/web
    ".html",
]
# These directories are skipped entirely during traversal
EXCLUDED_DIRS: list[str] = [
    # python
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".venv",
    "venv",
    "env",

    # git/github
    ".git",
    ".github",

    # frontend
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",

    # docs/generated
    "docs/build",
    "site",

    # testing
    "tests",
    "coverage",

    # migrations/generated
    "migrations",

    # static/media
    "staticfiles",
    "media",

    # IDE
    ".vscode",
    ".idea",
]

# ── FastAPI ───────────────────────────────────────────────────────
API_HOST: str = _optional("API_HOST", "localhost")
API_PORT: int = int(_optional("API_PORT", "8000"))

# ── Default repo ──────────────────────────────────────────────────
# Pre-indexed on server startup — set to empty string to disable
DEFAULT_REPO_OWNER: str = _optional("DEFAULT_REPO_OWNER", "karpathy")
DEFAULT_REPO_NAME: str  = _optional("DEFAULT_REPO_NAME", "minGPT")
DEFAULT_BRANCH: str     = _optional("DEFAULT_BRANCH", "master")
