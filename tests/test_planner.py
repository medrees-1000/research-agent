import asyncio

from agents import planner
from agents.schemas import Finding, Plan, SubTask


class FakeLLM:
    async def ainvoke(self, messages):
        task = SubTask(
            id="1", question="q", company="AAPL", period="latest", section="mdna"
        )
        return Plan(sub_tasks=[task] * 3)


def test_second_visit(monkeypatch):
    monkeypatch.setattr(planner, "_build_llm", FakeLLM)
    done = [Finding(sub_task_id=i, status="ok") for i in ("1", "2", "3")]
    state = {"question": "q", "findings": done, "missing": ["x"], "next_task": 3}

    update = asyncio.run(planner.planner_node(state))

    ids = [t.id for t in update["sub_tasks"]]
    assert len(ids) == len(set(ids)) == 2
    assert not set(ids) & {"1", "2", "3"}
    assert update["next_task"] == 0
    assert update["loop_count"] == 1


def test_second_visit_skips_sections_already_read(monkeypatch):
    monkeypatch.setattr(planner, "_build_llm", FakeLLM)  # plans AAPL latest mdna
    read = Finding(sub_task_id="1", status="ok", company="AAPL", period="latest", section="mdna")
    failed = read.model_copy(update={"status": "failed"})

    def plan(finding):
        state = {"question": "q", "findings": [finding], "missing": ["x"]}
        return asyncio.run(planner.planner_node(state))

    assert plan(read)["sub_tasks"] == [] and plan(read)["loop_count"] == 1
    assert len(plan(failed)["sub_tasks"]) == 2
