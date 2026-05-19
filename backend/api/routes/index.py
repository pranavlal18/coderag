from fastapi import APIRouter, HTTPException, Request

from backend.api.schemas import IndexRequest, IndexResponse
from backend.ingestion.pipeline import run_ingestion

router = APIRouter()


@router.post("/index", response_model=IndexResponse)
async def index_repo(
    request_data: IndexRequest,
    request: Request,
):
    repo_id = (
    f"{request_data.owner}_"
    f"{request_data.repo}"
).lower()
    """
    Ingest a GitHub repository and build the search index.

    This replaces any previously indexed repo — one index at a time.
    After this completes, /chat is ready to answer questions.
    """
    try:
        print(
            f"\nIndexing: "
            f"{request_data.owner}/"
            f"{request_data.repo} "
            f"({request_data.branch})"
        )

        vector_index, nodes = run_ingestion(
    owner=request_data.owner,
    repo=request_data.repo,
    repo_id=repo_id,
    branch=request_data.branch,
)

        # injected by middleware in main.py
        app_state = request.state.app_state

        from backend.retrieval.retriever import build_retriever
        from backend.graph.builder import build_graph

        retriever = build_retriever(vector_index, nodes)

        
        app_state["repos"][repo_id] = {
    "retriever": retriever,
    "graph": build_graph(retriever),
    "nodes": nodes,
}

        return IndexResponse(
            status="success",
            message=(
                f"Indexed "
                f"{request_data.owner}/"
                f"{request_data.repo} successfully."
            ),
            repo_id=repo_id,
            nodes_indexed=len(nodes),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))