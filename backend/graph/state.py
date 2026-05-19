"""
state.py — defines CodeRAGState, the single shared state for the LangGraph graph.

Every node reads from and writes to this state.
LangGraph passes it automatically between nodes.

The critical detail:
    chat_history uses Annotated[list, operator.add]
    This means each turn APPENDS to history — never overwrites it.
    Without this, every node that writes chat_history would erase previous turns.
"""

import operator
from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage


class CodeRAGState(TypedDict):

    # ── Input ─────────────────────────────────────────────────────
    # Exactly what the user typed — untouched
    raw_query: str

    # ── After condense_query node ─────────────────────────────────
    # On the first turn: same as raw_query (passthrough)
    # On follow-up turns: LLM-rewritten self-contained query
    # e.g. "What about the backward pass for that?"
    #   →  "What is the backward pass for the attention mechanism in minGPT?"
    condensed_query: str

    # ── After retrieve node ───────────────────────────────────────
    # Top-N chunks after hybrid search + reranking
    # Each dict contains: content, file_path, start_line, end_line, url, score
    retrieved_nodes: list[dict]

    # ── After synthesize node ─────────────────────────────────────
    # Final answer shown to the user
    answer: str

    # ── Persists across ALL turns ─────────────────────────────────
    # Annotated + operator.add: each turn appends, never overwrites
    # Contains alternating HumanMessage and AIMessage objects
    chat_history: Annotated[list[BaseMessage], operator.add]