"""
nodes.py — the three node functions that make up the LangGraph graph.

Each node:
    - receives the full CodeRAGState
    - does one focused job
    - returns a dict of only the keys it changed

condense_query  → rewrites follow-up questions into self-contained queries
retrieve        → hybrid search + rerank via LlamaIndex
synthesize      → LLM generates answer, appends Q&A to chat_history
"""

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq


from backend.graph.state import CodeRAGState
from backend.config import GROQ_API_KEY, LLM_MODEL

# ── LLM instance (shared across nodes) ───────────────────────────
_llm = ChatGroq(
    model=LLM_MODEL,
    api_key=GROQ_API_KEY,
    temperature=0,   # deterministic answers for code questions
)


# ── Node 1: condense_query ────────────────────────────────────────

def condense_query(state: CodeRAGState) -> dict:
    """
    Rewrite a follow-up question into a self-contained query.

    First turn:    no history → pass raw_query through unchanged
    Follow-up:     use history → LLM rewrites so retrieval works correctly

    Example:
        History:  Q:"How is attention implemented?" A:"In CausalSelfAttention..."
        Raw:      "What about the backward pass for that?"
        Condensed:"What is the backward pass for CausalSelfAttention in minGPT?"
    """
    history = state.get("chat_history", [])
    raw_query = state["raw_query"]

    # first turn — nothing to condense
    if not history:
        return {"condensed_query": raw_query}

    # build condensation prompt
    history_text = _format_history(history)

    messages = [
        SystemMessage(content=(
            "You are a query rewriter. Given a conversation history and a follow-up "
            "question, rewrite the follow-up into a single self-contained question "
            "that includes all necessary context from the history. "
            "Output ONLY the rewritten question. No explanation, no preamble."
        )),
        HumanMessage(content=(
            f"Conversation history:\n{history_text}\n\n"
            f"Follow-up question: {raw_query}\n\n"
            f"Rewritten question:"
        )),
    ]

    response = _llm.invoke(messages)
    condensed = response.content.strip()

    print(f"\nCondensed query: {condensed}")
    return {"condensed_query": condensed}


# ── Node 2: retrieve ──────────────────────────────────────────────

def retrieve(state: CodeRAGState,retriever) -> dict:
    """
    Run hybrid search + reranking via LlamaIndex.

    Uses the condensed_query (not raw_query) so follow-ups resolve correctly.
    Returns a list of dicts — one per retrieved chunk — with full metadata.
    """
    query = state["condensed_query"]

    # query_engine handles: multi-query expansion → hybrid search → reranking
    retrieved_nodes = retriever.retrieve(query)

    retrieved = []
    for node_with_score in retrieved_nodes:
        node = node_with_score.node
        retrieved.append({
            "content":    node.get_content(),
            "file_path":  node.metadata.get("file_path", ""),
            "file_name":  node.metadata.get("file_name", ""),
            "url":        node.metadata.get("url", ""),
            "start_line": node.metadata.get("start_line", ""),
            "end_line":   node.metadata.get("end_line", ""),
            "class_name": node.metadata.get("class_name", ""),
            "function_name": node.metadata.get("function_name", ""),
            "score":      round(node_with_score.score or 0, 4),
        })

    print(f"\nRetrieved {len(retrieved)} nodes after reranking")
    return {"retrieved_nodes": retrieved}


# ── Node 3: synthesize ────────────────────────────────────────────

def synthesize(state: CodeRAGState) -> dict:
    """
    Generate the final answer using the LLM with retrieved context.

    Also appends this turn's question and answer to chat_history.
    The Annotated[list, operator.add] in state means this APPENDS — not overwrites.
    """
    query = state["condensed_query"]
    nodes = state["retrieved_nodes"]
    history = state.get("chat_history", [])

    # format context with source citations
    context = _format_context(nodes)

    # build history text for conversational continuity
    history_text = _format_history(history) if history else ""

    messages = [
        SystemMessage(content=(
            "You are an expert code assistant helping users understand a GitHub codebase. "
            "Answer questions using ONLY the provided code context. "
            "Always mention the specific file name and function/class where you found the answer. "
            "If the context does not contain enough information to answer, say so clearly. "
            "Be concise and precise."
        )),
    ]

    if history_text:
        messages.append(HumanMessage(content=f"Previous conversation:\n{history_text}"))

    messages.append(HumanMessage(content=(
        f"Code context:\n{context}\n\n"
        f"Question: {query}"
    )))

    response = _llm.invoke(messages)
    answer = response.content.strip()

    # append this turn to history so future nodes can use it
    new_history = [
        HumanMessage(content=state["raw_query"]),
        AIMessage(content=answer),
    ]

    return {
        "answer": answer,
        "chat_history": new_history,   # operator.add appends this to existing history
    }


# ── Helpers ───────────────────────────────────────────────────────

def _format_context(nodes: list[dict]) -> str:
    """Format retrieved nodes into a readable context block for the LLM."""
    parts = []
    for i, node in enumerate(nodes, 1):
        header = f"[Source {i}] {node['file_path']}"
        if node.get("class_name"):
            header += f" — class {node['class_name']}"
        if node.get("function_name"):
            header += f" — def {node['function_name']}"
        if node.get("start_line"):
            header += f" (lines {node['start_line']}–{node['end_line']})"
        parts.append(f"{header}\n\n{node['content']}")

    return "\n\n---\n\n".join(parts)


def _format_history(history: list) -> str:
    """Format chat history into a readable string for prompts."""
    lines = []
    for msg in history:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        lines.append(f"{role}: {msg.content}")
    return "\n".join(lines)