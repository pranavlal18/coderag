"""
embeddings.py — sets up the HuggingFace embedding model.

Centralised here so swapping models is a one-line change in .env.
Also sets LlamaIndex's global Settings.embed_model so every
component (index, retriever) uses the same model automatically.
"""

from llama_index.core import Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from backend.config import EMBEDDING_MODEL

# module-level singleton — created once, reused everywhere
_embed_model: HuggingFaceEmbedding | None = None


def get_embed_model() -> HuggingFaceEmbedding:
    """
    Return the embedding model, creating it on first call.
    Downloads the model from HuggingFace on first run (~90MB for MiniLM).
    Subsequent runs load from local cache instantly.
    """
    global _embed_model

    if _embed_model is None:
        print(f"Loading embedding model: {EMBEDDING_MODEL}")
        _embed_model = HuggingFaceEmbedding(model_name=EMBEDDING_MODEL)

        # set globally so LlamaIndex components pick it up automatically
        Settings.embed_model = _embed_model
        print("Embedding model ready.")

    return _embed_model