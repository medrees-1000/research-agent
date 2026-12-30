import asyncio

import pytest

from agents import synthesizer
from agents.schemas import Claim, Finding, Report, Source

SOURCE = Source(id="a:mdna:0", accession_number="a", section="mdna", url="u", snippet="s")
FINDINGS = [
    Finding(sub_task_id="t1", status="ok", summary="Point [a:mdna:0]\n\nRead 1 of 3 chunks."),
    Finding(
        sub_task_id="t2",
        status="failed",
        error="boom",
        company="AAPL",
        period="previous",
        section="risk_factors",
    ),
]


class FakeLLM:
    async def ainvoke(self, messages):
        return Report(
            claims=[
                Claim(text="good", source_ids=["a:mdna:0", "made:up:1"]),
                Claim(text="invented", source_ids=["made:up:2"]),
            ],
            missing=["last year's MD&A"],
            message="model text",
        )


def run_node(**state):
    return asyncio.run(synthesizer.synthesizer_node({"question": "q", **state}))


def test_no_sources_means_no_model_call(monkeypatch):
    monkeypatch.setattr(synthesizer, "_build_llm", lambda: 1 / 0)

    update = run_node(findings=FINDINGS[1:], sources=[])

    report = update["report"]
    assert report.claims == [] and update["missing"] == []
    assert synthesizer.NO_SOURCES_MESSAGE in report.message
    for part in ("AAPL", "previous", "risk_factors"):
        assert part in report.message
    assert "boom" not in report.message  # raw errors stay in the logs


def test_checks_citations_and_adds_limitations(monkeypatch):
    monkeypatch.setattr(synthesizer, "_build_llm", FakeLLM)

    update = run_node(findings=FINDINGS, sources=[SOURCE])

    report = update["report"]
    assert [(c.text, c.source_ids) for c in report.claims] == [("good", ["a:mdna:0"])]
    assert "invented" in report.message
    assert "1 of 3" in report.message and "risk_factors" in report.message
    assert "model text" not in report.message
    assert update["missing"] == report.missing == ["last year's MD&A"]


def test_model_failure_is_not_hidden(monkeypatch):
    class BrokenLLM:
        async def ainvoke(self, messages):
            raise RuntimeError("model down")

    monkeypatch.setattr(synthesizer, "_build_llm", BrokenLLM)

    with pytest.raises(RuntimeError, match="model down"):
        run_node(findings=FINDINGS, sources=[SOURCE])


def test_no_claims_left_says_the_question_is_unanswered(monkeypatch):
    class EmptyLLM:
        async def ainvoke(self, messages):
            return Report(claims=[], missing=[])

    monkeypatch.setattr(synthesizer, "_build_llm", EmptyLLM)

    report = run_node(findings=FINDINGS, sources=[SOURCE])["report"]

    assert synthesizer.NO_ANSWER_MESSAGE in report.message
