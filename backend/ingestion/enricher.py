"""
enricher.py — injects context into every node's text before embedding.

Problem it solves:
    A function chunk isolated from its file loses location context.
    "def forward(self, x)" doesn't know it belongs to class GPT in model.py.
    The embedding captures what the function does but not where it lives.

Solution:
    Prepend file name, class name, and function name into the chunk text.
    Now the embedding captures BOTH meaning AND location.

Before enrichment:
    "def forward(self, x):
         B, T = x.size()
         ..."

After enrichment:
    "File: mingpt/model.py
     Class: GPT
     Function: forward

     def forward(self, x):
         B, T = x.size()
         ..."

This is one of the highest-impact, lowest-effort improvements in the pipeline.
"""

import re
from llama_index.core.schema import BaseNode


def enrich_nodes(nodes: list[BaseNode]) -> list[BaseNode]:
    """
    Inject context header into every node's text.
    Modifies nodes in place and returns them.
    """
    for node in nodes:
        ext = node.metadata.get("extension", "")

        if ext == ".py":
            _enrich_python_node(node)
        elif ext in (".md", ".rst"):
            _enrich_markdown_node(node)
        # other file types get no enrichment — they're usually short enough

    print(f"Enriched {len(nodes)} nodes with context headers")
    return nodes


def _enrich_python_node(node: BaseNode) -> None:
    """
    Prepend file path + detected class + detected function to Python chunks.
    Class and function names are extracted from the chunk text itself.
    """
    file_path = node.metadata.get("file_path", "")
    original_text = node.get_content()

    class_name = _extract_class_name(original_text)
    func_name = _extract_function_name(original_text)

    header_parts = [f"File: {file_path}"]
    if class_name:
        header_parts.append(f"Class: {class_name}")
    if func_name:
        header_parts.append(f"Function: {func_name}")

    header = "\n".join(header_parts)
    enriched = f"{header}\n\n{original_text}"

    node.set_content(enriched)

    # also store in metadata for retrieval display
    if class_name:
        node.metadata["class_name"] = class_name
    if func_name:
        node.metadata["function_name"] = func_name


def _enrich_markdown_node(node: BaseNode) -> None:
    """
    Prepend file path + detected section heading to markdown chunks.
    """
    file_path = node.metadata.get("file_path", "")
    original_text = node.get_content()

    heading = _extract_heading(original_text)

    header_parts = [f"File: {file_path}"]
    if heading:
        header_parts.append(f"Section: {heading}")

    header = "\n".join(header_parts)
    enriched = f"{header}\n\n{original_text}"

    node.set_content(enriched)

    if heading:
        node.metadata["section_heading"] = heading


# ── Extraction helpers ────────────────────────────────────────────

def _extract_class_name(text: str) -> str:
    """Find the first class definition in the chunk."""
    match = re.search(r"^class\s+(\w+)", text, re.MULTILINE)
    return match.group(1) if match else ""


def _extract_function_name(text: str) -> str:
    """Find the first function/method definition in the chunk."""
    match = re.search(r"^(?:    )?def\s+(\w+)", text, re.MULTILINE)
    return match.group(1) if match else ""


def _extract_heading(text: str) -> str:
    """Find the first markdown heading in the chunk."""
    match = re.search(r"^#{1,6}\s+(.+)", text, re.MULTILINE)
    return match.group(1).strip() if match else ""