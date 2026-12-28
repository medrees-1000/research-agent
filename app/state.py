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
    # TODO 1: sub_tasks   - the Planner's to-do list
    # TODO 2: next_task   - position of the next sub-task to run
    # TODO 3: findings    - one Finding per research agent run
    # TODO 4: sources     - every Source collected
    # TODO 5: missing     - what the Synthesizer still needs
    # TODO 6: loop_count  - trips back to the Planner so far
    # TODO 7: report      - the final Report
    #
    # For each one, decide: replace or add? Ask yourself what happens to the
    # old value when a second node writes the same key.
    sub_tasks: list[SubTask]
    next_task: int
    findings: Annotated[list[Finding], operator.add]
    loop_count: int
    sources: Annotated[list[Source], operator.add]
    missing: list[str]
    report: Report | None
