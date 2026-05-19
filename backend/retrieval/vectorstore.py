"""
vectorstore.py — sets up the ChromaDB persistent vector store.

Opens the collection if it already exists (server restarts don't re-embed).
Creates it fresh if it doesn't exist yet (first ingestion run).
"""
import chromadb

from llama_index.vector_stores.chroma import ChromaVectorStore

from backend.config import CHROMA_PATH


# repo_id -> vector store
_vector_stores: dict[str, ChromaVectorStore] = {}


def _collection_name(repo_id: str) -> str:
    """
    Convert repo_id into a valid Chroma collection name.
    """
    return repo_id.lower().replace("/", "_").replace("-", "_")


def get_vector_store(repo_id: str) -> ChromaVectorStore:
    """
    Return repo-specific Chroma vector store.
    """

    global _vector_stores

    if repo_id in _vector_stores:
        return _vector_stores[repo_id]

    chroma_client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection_name = _collection_name(repo_id)

    collection = chroma_client.get_or_create_collection(
        collection_name
    )

    vector_store = ChromaVectorStore(
        chroma_collection=collection
    )

    _vector_stores[repo_id] = vector_store

    print(
        f"ChromaDB connected: "
        f"{collection_name}"
    )

    return vector_store


def collection_has_data(repo_id: str) -> bool:
    """
    Check whether repo collection exists and has nodes.
    """

    chroma_client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection_name = _collection_name(repo_id)

    try:
        collection = chroma_client.get_collection(
            collection_name
        )

        return collection.count() > 0

    except Exception:
        return False