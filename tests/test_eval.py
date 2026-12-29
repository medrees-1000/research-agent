import asyncio

import pytest

from eval import run_eval

REPORT = {"claims": [{"text": "t", "source_ids": ["a", "b"]}], "missing": [], "message": ""}
DONE = {"status": "done", "report": REPORT}
CASE = {"id": "q", "question": "q", "min_sources": 2, "must_cover": ["x", "y"]}


def judge(*covered):
    class FakeJudge:
        async def ainvoke(self, messages):
            return run_eval.Judgement(
                verdicts=[run_eval.Verdict(point="p", covered=c, reason="r") for c in covered]
            )

    return FakeJudge


@pytest.mark.parametrize(
    "covered, min_sources, passed",
    [((True, True), 2, True), ((True, False), 2, False), ((True, True), 3, False), ((True,), 2, False)],
)
def test_score(monkeypatch, covered, min_sources, passed):
    monkeypatch.setattr(run_eval, "_build_judge", judge(*covered))

    assert asyncio.run(run_eval.score({**CASE, "min_sources": min_sources}, DONE))[0] is passed


def test_unfinished_job_fails_without_a_judge_call(monkeypatch):
    monkeypatch.setattr(run_eval, "_build_judge", lambda: 1 / 0)

    passed, reasons = asyncio.run(run_eval.score(CASE, {"status": "failed"}))

    assert not passed and "failed" in reasons[0]
