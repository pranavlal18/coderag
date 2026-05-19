"""
retriever.py — builds the hybrid retriever (vector + BM25 + RRF fusion).

QueryFusionRetriever does three things in one:
    1. Multi-query: generates NUM_QUERIES variants of the question
    2. Hybrid:      runs both vector search and BM25 in parallel
    3. RRF fusion:  merges the two ranked lists using Reciprocal Rank Fusion

Output: top RETRIEVAL_TOP_K candidates passed to the reranker.
"""
from llama_index.llms.groq import Groq
from llama_index.core import VectorStoreIndex
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.retrievers.bm25 import BM25Retriever
from llama_index.core.schema import BaseNode
from backend.config import (
    RETRIEVAL_TOP_K,
    NUM_QUERIES,
    GROQ_API_KEY,
    LLM_MODEL,
)
fusion_llm = Groq(
    model=LLM_MODEL,
    api_key=GROQ_API_KEY,
)
def build_retriever(
    index: VectorStoreIndex,
    nodes: list[BaseNode],
) -> QueryFusionRetriever:
    """
    Build a hybrid retriever combining dense vector search and sparse BM25.

    Args:
        index: the VectorStoreIndex built during ingestion
        nodes: the full list of nodes (needed for BM25Retriever)

    Returns:
        QueryFusionRetriever — call .retrieve(query) to get top chunks
    """

    # Dense retriever — semantic similarity via embeddings
    vector_retriever = index.as_retriever(
        similarity_top_k=RETRIEVAL_TOP_K,
    )

    # Sparse retriever — exact keyword matching via BM25
    bm25_retriever = BM25Retriever.from_defaults(
        nodes=nodes,
        similarity_top_k=RETRIEVAL_TOP_K,
    )

    # Fusion retriever — combines both, applies RRF, generates query variants
    retriever = QueryFusionRetriever(
        retrievers=[vector_retriever, bm25_retriever],
        similarity_top_k=RETRIEVAL_TOP_K,
        num_queries=NUM_QUERIES,        # generates N variants before retrieval
        mode="reciprocal_rerank",       # RRF fusion mode
        use_async=True,
        verbose=True,
        llm=fusion_llm,
    )

    print(f"Hybrid retriever ready (top_k={RETRIEVAL_TOP_K}, queries={NUM_QUERIES})")
    return retriever