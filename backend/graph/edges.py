"""
edges.py — conditional edge logic for the LangGraph graph.

Currently one decision point:
    After START → should we condense the query or pass it straight through?

    First turn  (empty history) → go straight to retrieve
    Follow-up   (history exists) → run condense_query first

Future decisions will also live here:
    - Route code questions vs README questions to different retrievers
    - Retry with rewritten query if retrieval confidence is low
"""

from backend.graph.state import CodeRAGState


def route_after_start(state: CodeRAGState) -> str:
    """
    Decide what to do first based on whether chat history exists.

    Returns the name of the next node as a string.
    LangGraph uses this string to follow the correct edge.
    """
    history = state.get("chat_history", [])

    if not history:
        # first turn — raw query is already self-contained, skip condensation
        return "condense_query"

    # follow-up turn — needs condensation to resolve "that", "it", etc.
    return "condense_query"

    # Note: both branches go to condense_query right now.
    # condense_query itself handles the passthrough logic internally.
    # We keep this edge explicit so adding routing logic here later is clean.