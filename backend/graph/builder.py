"""
builder.py — assembles and compiles the LangGraph graph.

Topology:
    START → condense_query → retrieve → synthesize → END

The graph is compiled once and reused for every conversation turn.
query_engine is injected at build time so nodes can call LlamaIndex.
"""

from functools import partial
from langgraph.graph import StateGraph, START, END

from backend.graph.state import CodeRAGState
from backend.graph.nodes import condense_query, retrieve, synthesize
from backend.graph.edges import route_after_start


def build_graph(retriever):
    """
    Build and compile the LangGraph conversation graph.

    Args:
        query_engine: LlamaIndex RetrieverQueryEngine
                      (built from hybrid retriever + reranker)

    Returns:
        Compiled LangGraph graph — call graph.invoke(state) to run a turn
    """

    # bind query_engine into retrieve node so it doesn't need to be in state
    retrieve_with_engine = partial(retrieve, retriever=retriever)

    # ── Build graph ───────────────────────────────────────────────
    graph_builder = StateGraph(CodeRAGState)

    # add nodes
    graph_builder.add_node("condense_query", condense_query)
    graph_builder.add_node("retrieve",       retrieve_with_engine)
    graph_builder.add_node("synthesize",     synthesize)

    # add edges
    graph_builder.add_edge(START,            "condense_query")
    graph_builder.add_edge("condense_query", "retrieve")
    graph_builder.add_edge("retrieve",       "synthesize")
    graph_builder.add_edge("synthesize",     END)

    # compile
    graph = graph_builder.compile()

    print("LangGraph graph compiled successfully.")
    return graph