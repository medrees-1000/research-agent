import asyncio

import pytest
from langgraph.graph import END

from agents import planner
from agents.schemas import Finding, Plan
from app import graph

OK = Finding(sub_task_id="1", status="ok")
FAILED = Finding(sub_task_id="2", status="failed")


@pytest.mark.parametrize(
    "state, expected",
    [
        ({"sub_tasks": ["t"], "loop_count": 0}, "research_agent"),
        ({"sub_tasks": []}, "insufficient"),
        ({"sub_tasks": [], "loop_count": 1}, "synthesizer"),
    ],
)
def test_after_plan(state, expected):
    assert graph.route_after_plan(state) == expected


def test_after_research():
    state = {"sub_tasks": ["a", "b"], "next_task": 1}
    assert graph.route_after_research(state) == "research_agent"
    assert graph.route_after_research({**state, "next_task": 2}) == "synthesizer"


@pytest.mark.parametrize(
    "findings, missing, loops, expected",
    [
        ([OK, FAILED], ["x"], 0, "planner"),
        ([OK], [], 0, END),
        ([OK], ["x"], 1, END),
        ([FAILED, FAILED], ["x"], 0, END),
    ],
)
def test_after_synthesis(findings, missing, loops, expected):
    state = {"findings": findings, "missing": missing, "loop_count": loops}
    assert graph.route_after_synthesis(state) == expected


def test_empty_plan_tells_the_user(monkeypatch):
    class EmptyPlanner:
        async def ainvoke(self, messages):
            return Plan(sub_tasks=[])

    monkeypatch.setattr(planner, "_build_llm", EmptyPlanner)
    result = asyncio.run(graph.build_graph().ainvoke({"question": "q"}))

    assert result["report"].message
    assert result["report"].claims == []
