"""The StateGraph: nodes, edges and routing."""

from app.state import ResearchState


def route_after_plan(state: ResearchState):
    """Routing rule (write it here in your words).

    No sub-tasks -> finish with "insufficient input".
    Otherwise -> researcher (or a list of `Send` objects to fan out).
    """
    raise NotImplementedError


def route_after_synthesis(state: ResearchState):
    """Missing information and under the iteration cap -> planner; else END."""
    raise NotImplementedError


def build_graph():
    """Build and compile the StateGraph(ResearchState)."""
    raise NotImplementedError
