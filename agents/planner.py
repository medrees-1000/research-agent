"""Planner: question -> structured sub-tasks."""

from app.state import ResearchState


async def planner_node(state: ResearchState) -> dict:
    """Return a partial state update with the plan.

    TODO 1: build ChatAnthropic(model=config.PLANNER_MODEL)
    TODO 2: constrain output with .with_structured_output(Plan)
    TODO 3: handle a vague question by returning an empty plan
    """
    raise NotImplementedError
