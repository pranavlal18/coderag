"""
pipeline.py — orchestrates the full ingestion run end to end.

Order:
    1. Read files from GitHub      (github_reader)
    2. Chunk into nodes            (chunker)
    3. Enrich nodes with context   (enricher)
    4. Embed and store in ChromaDB (embeddings + vectorstore)

Returns the built VectorStoreIndex — used by the retriever at query time.
Called by scripts/ingest.py from the CLI.
"""

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.schema import BaseNode

from backend.ingestion.github_reader import load_github_repo
from backend.ingestion.chunker import chunk_documents
from backend.ingestion.enricher import enrich_nodes
from backend.retrieval.embeddings import get_embed_model
from backend.retrieval.vectorstore import get_vector_store


def run_ingestion(
    owner: str,
    repo: str,
    repo_id: str,
    branch: str = "master",
) -> VectorStoreIndex:
    """
    Full ingestion pipeline for a GitHub repo.

    Args:
        owner:  GitHub username or org, e.g. "karpathy"
        repo:   Repository name, e.g. "minGPT"
        branch: Branch to index, e.g. "master"

    Returns:
        VectorStoreIndex — ready for querying
    """

    print(f"\n{'='*50}")
    print(f"Starting ingestion: {owner}/{repo} ({branch})")
    print(f"{'='*50}\n")

    # ── Step 1: Load files from GitHub ───────────────────────────
    print("Step 1/4 — Loading files from GitHub...")
    documents = load_github_repo(owner=owner, repo=repo, branch=branch)

    if not documents:
        raise ValueError(
            f"No documents loaded from {owner}/{repo}. "
            "Check your GITHUB_TOKEN and repo filters."
        )

    # ── Step 2: Chunk documents into nodes ───────────────────────
    print("\nStep 2/4 — Chunking documents...")
    nodes = chunk_documents(documents)

    # ── Step 3: Enrich nodes with context headers ─────────────────
    print("\nStep 3/4 — Enriching nodes with context...")
    nodes = enrich_nodes(nodes)

    # ── Step 4: Embed and store ───────────────────────────────────
    print("\nStep 4/4 — Embedding and storing in ChromaDB...")
    index = _build_index(nodes, repo_id)

    print(f"\n{'='*50}")
    print(f"Ingestion complete. {len(nodes)} nodes indexed.")
    print(f"{'='*50}\n")

    return index, nodes


def _build_index(
    nodes: list[BaseNode],
    repo_id: str,
) -> VectorStoreIndex:
    """Embed nodes and store in ChromaDB. Return the index."""
    embed_model = get_embed_model()
    vector_store = get_vector_store(repo_id)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex(
        nodes=nodes,
        storage_context=storage_context,
        embed_model=embed_model,
        show_progress=True,
    )

    return index


def load_existing_index() -> VectorStoreIndex:
    """
    Load an already-built index from ChromaDB without re-ingesting.
    Use this on server startup when the index was built in a previous run.
    """
    embed_model = get_embed_model()
    vector_store = get_vector_store()
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store,
        storage_context=storage_context,
        embed_model=embed_model,
    )

    print("Loaded existing index from ChromaDB.")
    return index