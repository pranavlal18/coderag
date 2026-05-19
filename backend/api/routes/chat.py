"""
routes/chat.py — POST /chat endpoint.

Receives a question + session_id from the frontend.
Runs it through the LangGraph graph (which handles memory per session).
Returns the answer and source citations.
"""
from fastapi import APIRouter, HTTPException, Request

from backend.api.schemas import (
    ChatRequest,
    ChatResponse,
    SourceNode,
)
from backend.graph.state import CodeRAGState

router = APIRouter()

# session memory store — maps session_id → chat_history
_session_histories: dict[
    tuple[str, str],
    list
] = {}

@router.post("/chat", response_model=ChatResponse)
async def chat(
    chat_request: ChatRequest,
    request: Request,
):
    """
    Run one conversational turn through the LangGraph graph.

    Memory is maintained per session_id — different browser tabs
    get independent conversation histories.
    """

    app_state = request.state.app_state
    repo_state = app_state["repos"].get(
    chat_request.repo_id
)

    if repo_state is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not indexed."
        )

    graph = repo_state["graph"]

    if graph is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Index not ready. "
                "Please index a repository first via POST /index."
            )
        )

    # retrieve this session's history
   
    session_key = (
    chat_request.repo_id,
    chat_request.session_id,)

    history = _session_histories.get(
        session_key,
        [],)

    # build initial state
    initial_state: CodeRAGState = {
        "raw_query":       chat_request.question,
        "condensed_query": "",
        "retrieved_nodes": [],
        "answer":          "",
        "chat_history":    history,
    }

    try:
        # run LangGraph pipeline
        result = graph.invoke(initial_state)

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Graph error: {str(e)}"
        )

    # persist updated history
    _session_histories[
    session_key
] = result["chat_history"][-6:]

    # format citations
    sources = [
        SourceNode(
            file_path=node.get("file_path", ""),
            file_name=node.get("file_name", ""),
            url=node.get("url", ""),
            start_line=str(node.get("start_line", "")),
            end_line=str(node.get("end_line", "")),
            class_name=node.get("class_name", ""),
            function_name=node.get("function_name", ""),
            score=node.get("score", 0.0),
        )
        for node in result["retrieved_nodes"]
    ]

    return ChatResponse(
        answer=result["answer"],
        sources=sources,
    )