import pytest
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agents.schemas import Finding, Plan, SubTask
from app.state import ResearchState


def test_schema_limits():
    assert Plan(sub_tasks=[]).sub_tasks == []
    task = SubTask(id="1", question="q", company="AAPL", period="latest", section="mdna")
    with pytest.raises(ValidationError):
        Plan(sub_tasks=[task] * 5)
    with pytest.raises(ValidationError):
        Finding(sub_task_id="1", status="maybe")


def test_findings_from_two_runs_are_both_kept():
    def fake_agent(task_id):
        return lambda state: {"findings": [Finding(sub_task_id=task_id, status="ok")]}

    builder = StateGraph(ResearchState)
    builder.add_node("first", fake_agent("1"))
    builder.add_node("second", fake_agent("2"))
    builder.add_edge(START, "first")
    builder.add_edge("first", "second")
    builder.add_edge("second", END)

    result = builder.compile().invoke({"question": "q"})

    assert [f.sub_task_id for f in result["findings"]] == ["1", "2"]
