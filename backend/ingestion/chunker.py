"""
chunker.py — splits Documents into Nodes using structure-aware splitters.

Python files  → CodeSplitter  (tree-sitter AST, respects function/class boundaries)
Markdown files → MarkdownNodeParser (respects heading boundaries)
Everything else → simple character splitter as fallback

Output: list of Nodes, each carrying inherited metadata + start_line/end_line.
"""

from llama_index.core import Document
from llama_index.core.schema import BaseNode
from llama_index.core.node_parser import (
    CodeSplitter,
    MarkdownNodeParser,
    SentenceSplitter,
)
from backend.config import (
    CODE_CHUNK_LINES,
    CODE_CHUNK_OVERLAP,
    CODE_MAX_CHARS,
)

# ── Splitter instances (created once, reused for every document) ──
_code_splitter = CodeSplitter(
    language="python",
    chunk_lines=CODE_CHUNK_LINES,           # ~40 lines per chunk
    chunk_lines_overlap=CODE_CHUNK_OVERLAP, # 10 lines bleed into next chunk
    max_chars=CODE_MAX_CHARS,               # hard cap, fallback if function too large
)

_markdown_splitter = MarkdownNodeParser()

_fallback_splitter = SentenceSplitter(
    chunk_size=512,
    chunk_overlap=64,
)

# ── Extension routing ─────────────────────────────────────────────
_EXT_TO_SPLITTER = {
    ".py":  _code_splitter,
    ".md":  _markdown_splitter,
    ".rst": _markdown_splitter,   # RST is structured prose like markdown
}


def chunk_documents(documents: list[Document]) -> list[BaseNode]:
    """
    Route each Document to the right splitter based on file extension.
    Returns a flat list of Nodes with metadata inherited from parent Documents.
    """
    nodes: list[BaseNode] = []

    for doc in documents:
        file_name = doc.metadata.get("file_name", "")
        ext = _get_extension(file_name)
        splitter = _EXT_TO_SPLITTER.get(ext, _fallback_splitter)

        try:
            # debug
            print(type(doc.text), file_name)

            # Fix bytes → string for CodeSplitter
            if isinstance(doc.text, bytes):
                doc.text = doc.text.decode("utf-8")
            file_nodes = splitter.get_nodes_from_documents([doc])

            # tag each node with its extension for later filtering
            for node in file_nodes:
                node.metadata["extension"] = ext

            nodes.extend(file_nodes)

        except Exception as e:
            # if AST parsing fails (e.g. file has syntax errors),
            # fall back to the plain splitter rather than crashing
            print(f"  Warning: CodeSplitter failed on {file_name} ({e})")
            print(f"  Falling back to SentenceSplitter for this file.")
            fallback_nodes = _fallback_splitter.get_nodes_from_documents([doc])
            for node in fallback_nodes:
                node.metadata["extension"] = ext
            nodes.extend(fallback_nodes)

    print(f"\nChunking complete: {len(documents)} files → {len(nodes)} nodes")
    _print_chunk_summary(nodes)
    return nodes


def _get_extension(file_name: str) -> str:
    """Extract file extension including the dot, e.g. 'model.py' → '.py'"""
    if "." not in file_name:
        return ""
    return "." + file_name.rsplit(".", 1)[-1].lower()


def _print_chunk_summary(nodes: list[BaseNode]) -> None:
    """Print node count per file type — useful for verifying chunking."""
    ext_counts: dict[str, int] = {}
    for node in nodes:
        ext = node.metadata.get("extension", "other")
        ext_counts[ext] = ext_counts.get(ext, 0) + 1

    for ext, count in sorted(ext_counts.items()):
        print(f"  {ext:10} {count} nodes")