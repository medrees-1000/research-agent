"""The StateGraph: nodes, edges and routing.

Routing rule, in plain words:
  1. After the Planner: run the research agent if there are sub-tasks. With none on the
     first visit, reply "not enough information". With none on a second visit, write the
     report from what was already found.
  2. After the research agent: run it again until every sub-task is done.
  3. After the Synthesizer: go back to the Planner only if something fetchable is missing,
     the one trip has not been used, and not every sub-task failed (a shared failure,
     such as the MCP server being down, would only repeat).

A routing function only READS state and returns the name of the next node.
"""

from langgraph.graph import END, START, StateGraph

from agents.planner import planner_node
from agents.researcher import researcher_node
from agents.synthesizer import synthesizer_node
from agents.schemas import Report
from app.state import ResearchState

MAX_LOOPS = 1  # trips back to the Planner

INSUFFICIENT_MESSAGE = (
    "I could not find enough information in the available SEC filings "
    "to answer this question."
)


def route_after_plan(state: ResearchState) -> str:
    """Rule 1: "research_agent", "synthesizer" or "insufficient"."""
    sub_tasks = state.get("sub_tasks") or []
    if sub_tasks:
        return "research_agent"

    loop_count = state.get("loop_count") or 0
    if loop_count > 0:
        return "synthesizer"

    return "insufficient"


def route_after_research(state: ResearchState) -> str:
    """Rule 2: "research_agent" while sub-tasks remain, else "synthesizer"."""
    next_task = state.get("next_task") or 0
    sub_tasks = state.get("sub_tasks") or []
    return "research_agent" if next_task < len(sub_tasks) else "synthesizer"


def route_after_synthesis(state: ResearchState) -> str:
    """Rule 3: "planner" or END.

    `state["missing"]` holds only things that could still be fetched.
    """
    missing = state.get("missing") or []
    if not missing:
        return END

    loop_count = state.get("loop_count") or 0
    if loop_count >= MAX_LOOPS:
        return END

    findings = state.get("findings") or []
    if findings and all(f.status == "failed" for f in findings):
        return END

    return "planner"

async def _insufficient_node(state: ResearchState) -> dict:
    """Return a fallback Report when no sub-tasks can be planned or executed."""
    return {"report": Report(claims=[], missing=[], message=INSUFFICIENT_MESSAGE)}

def build_graph():
    """Build and compile the graph."""
    graph = StateGraph(ResearchState)
    graph.add_node("planner", planner_node)
    graph.add_node("research_agent", researcher_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("insufficient", _insufficient_node)
    
    graph.add_edge(START, "planner")
    graph.add_conditional_edges(
        "planner",
        route_after_plan, 
        {
            "research_agent": "research_agent",
            "synthesizer": "synthesizer",
            "insufficient": "insufficient",
        },
        )
    graph.add_conditional_edges(
        "research_agent",
        route_after_research,
        {
            "research_agent": "research_agent",
            "synthesizer": "synthesizer",
        },
    )
    graph.add_conditional_edges(
        "synthesizer",
        route_after_synthesis,
        {
            "planner": "planner",
            END: END
        },
    )
    
    graph.add_edge("insufficient", END)
    
    return graph.compile()    

