"""The test client runs background tasks before `post` returns, so one GET is enough."""

import asyncio

import pytest
from fastapi.testclient import TestClient

from agents.schemas import Finding, Report
from app import jobs
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


class FakeGraph:
    async def ainvoke(self, state):
        failed = Finding(sub_task_id="t1", status="failed", error="secret detail")
        return {"report": Report(claims=[], missing=[], message="no answer"), "findings": [failed]}


class BrokenGraph:
    async def ainvoke(self, state):
        raise RuntimeError("secret detail")


def submit(monkeypatch, graph):
    monkeypatch.setattr(jobs, "build_graph", graph)
    response = client.post("/research", json={"question": "  What are Apple's risks?  "})
    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    return client.get(f"/jobs/{response.json()['job_id']}")


def test_job_finishes_with_a_report(monkeypatch):
    response = submit(monkeypatch, FakeGraph)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["report"]["message"] == "no answer"
    assert body["error"] is None


def test_failed_job_hides_internal_details(monkeypatch):
    body = submit(monkeypatch, BrokenGraph).json()

    assert body["status"] == "failed" and body["report"] is None
    assert body["error"]["message"]
    assert "secret detail" not in str(body)


@pytest.mark.parametrize("payload", [{}, {"question": ""}, {"question": "   "}, {"question": "x" * 501}])
def test_bad_question_is_400(payload):
    response = client.post("/research", json=payload)

    assert response.status_code == 400
    assert set(response.json()["error"]) == {"code", "message"}


@pytest.mark.parametrize("path", ["/jobs/nope", "/no-such-route"])
def test_unknown_is_404_in_the_same_shape(path):
    response = client.get(path)

    assert response.status_code == 404
    assert set(response.json()["error"]) == {"code", "message"}


def test_unexpected_error_is_a_clean_500(monkeypatch):
    from app import main

    def boom(job_id):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(main.jobs, "get", boom)
    response = client.get("/jobs/x")

    assert response.status_code == 500
    assert set(response.json()["error"]) == {"code", "message"}
    assert "secret detail" not in response.text


def test_only_two_jobs_run_at_once(monkeypatch):
    running, peak = 0, 0

    class SlowGraph:
        async def ainvoke(self, state):
            nonlocal running, peak
            running += 1
            peak = max(peak, running)
            await asyncio.sleep(0.01)
            running -= 1
            return {"report": Report(claims=[], missing=[]), "findings": []}

    monkeypatch.setattr(jobs, "build_graph", SlowGraph)

    async def run_five():
        store = jobs.JobStore()
        ids = [store.create("q") for _ in range(5)]
        await asyncio.gather(*(store.run(i) for i in ids))
        return [store.get(i).status for i in ids]

    statuses = asyncio.run(run_five())

    assert peak == jobs.MAX_RUNNING_JOBS == 2
    assert statuses == ["done"] * 5


def test_requests_are_logged_with_route_status_and_job_id(monkeypatch, caplog):
    from app import main

    caplog.set_level("INFO", logger="app.main")
    job_id = submit(monkeypatch, FakeGraph).json()["job_id"]
    monkeypatch.setattr(main.jobs, "get", lambda job_id: 1 / 0)
    client.get("/jobs/x")

    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("request ")]
    assert f"route=/research status=202" in lines[0] and f"job_id={job_id}" in lines[0]
    assert "route=/jobs/{job_id} status=200" in lines[1] and f"job_id={job_id}" in lines[1]
    assert "status=500" in lines[2] and "duration_ms=" in lines[2]
