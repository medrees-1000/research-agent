"""Graph state."""

from typing import TypedDict


class ResearchState(TypedDict, total=False):
    question: str
    # TODO: sub-tasks, findings, sources, errors, report, iteration count.
    # Keys written by parallel researchers need a reducer, e.g.
    #   Annotated[list[X], operator.add]
