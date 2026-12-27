"""Synthesizer: findings -> cited report."""

from app.state import ResearchState


async def synthesizer_node(state: ResearchState) -> dict:
    """Return the report as a partial state update.

    TODO 1: structured output as Report
    TODO 2: drop or flag citations whose source id is not in state
    TODO 3: record missing information so the graph can loop back once
    """
    raise NotImplementedError
