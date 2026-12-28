"""The StateGraph: nodes, edges and routing.

A routing function only READS state and returns the name of the next node.
It cannot change state.
"""

from langgraph.graph import END, START, StateGraph

from agents.planner import planner_node
from agents.researcher import researcher_node
from agents.synthesizer import synthesizer_node

from agents.schemas import Report
from app.state import ResearchState
from agents.schemas import Report

MAX_LOOPS = 1  # trips back to the Planner

INSUFFICIENT_MESSAGE = (
    "I could not find enough information in the available SEC filings "
    "to answer this question."
)


def route_after_plan(state: ResearchState) -> str:
    """Return "research_agent", "synthesizer" or "insufficient".

    TODO 1: there are sub-tasks to run.
    TODO 2: no sub-tasks on the first visit.
    TODO 3: no sub-tasks on the second visit (keep the earlier results).
    """
    sub_tasks = state.get("sub_tasks") or []
    if sub_tasks:
        return "research_agent"

    loop_count = state.get("loop_count") or 0
    if loop_count > 0:
        return "synthesizer"

    return "insufficient"


def route_after_research(state: ResearchState) -> str:
    """Return "research_agent" while tasks remain, else "synthesizer".

    TODO 4: compare the bookmark with the length of the to-do list.
    """
    next_task = state.get("next_task") or 0
    sub_tasks = state.get("sub_tasks") or []
    return "research_agent" if next_task < len(sub_tasks) else "synthesizer"


def route_after_synthesis(state: ResearchState) -> str:
    """Return "planner" or END.

    `state["missing"]` holds only things that could still be fetched.

    TODO 5: nothing missing.
    TODO 6: the trip back is already used.
    TODO 7: every finding failed.
    TODO 8: otherwise go back. Write the routing rule in your own words here.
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
    """Build and compile the StateGraph(ResearchState). Next step."""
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

