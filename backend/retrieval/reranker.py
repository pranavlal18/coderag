"""
reranker.py — cross-encoder reranker that filters top-K down to top-N.

After hybrid search returns RETRIEVAL_TOP_K candidates (e.g. 20),
the cross-encoder scores each (query, chunk) pair jointly and keeps
only the RERANK_TOP_N most relevant (e.g. 5) for the LLM.

Why cross-encoder and not bi-encoder for reranking:
    Bi-encoder: encodes query and chunk separately → fast but approximate
    Cross-encoder: reads query + chunk together → slower but much more accurate
    We use bi-encoder for fast initial retrieval, cross-encoder for precise reranking.
"""

from llama_index.postprocessor.sbert_rerank import (
    SentenceTransformerRerank,
)
from backend.config import RERANKER_MODEL, RERANK_TOP_N

# module-level singleton
_reranker: SentenceTransformerRerank | None = None


def get_reranker() -> SentenceTransformerRerank:
    """
    Return the reranker postprocessor, creating it on first call.
    Downloads the cross-encoder model from HuggingFace on first run.
    """
    global _reranker

    if _reranker is None:
        print(f"Loading reranker model: {RERANKER_MODEL}")
        _reranker = SentenceTransformerRerank(
            model=RERANKER_MODEL,
            top_n=RERANK_TOP_N,
        )
        print(f"Reranker ready (top_n={RERANK_TOP_N})")

    return _reranker