"""Graph state: the shared notebook every node reads from and writes to.

A node returns only the keys it changes. By default the new value REPLACES the
old one. To ADD to a list instead, attach a reducer:

    name: Annotated[list[X], operator.add]
"""

from typing import TypedDict, Annotated
import operator
from agents.schemas import SubTask, Report, Source, Finding


class ResearchState(TypedDict, total=False):
    question: str
    sub_tasks: list[SubTask]                            # the Planner's to-do list
    next_task: int                                      # position of the next one to run
    findings: Annotated[list[Finding], operator.add]    # added to: one per research run
    loop_count: int                                     # trips back to the Planner
    sources: Annotated[list[Source], operator.add]      # added to: every chunk read
    missing: list[str]                                  # what the Synthesizer still needs
    report: Report | None
