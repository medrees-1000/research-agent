import asyncio
import json
from contextlib import asynccontextmanager

from langchain_core.messages import AIMessage

from agents import researcher
from agents.schemas import SubTask

TASK = SubTask(id="t1", question="q", company="AAPL", period="latest", section="mdna")
FILINGS = [
    {"accession_number": "new", "fiscal_year": 2026},
    {"accession_number": "old", "fiscal_year": 2025},
]


class FakeTool:
    def __init__(self, name, result):
        self.name, self.result, self.calls = name, result, []

    async def ainvoke(self, args):
        self.calls.append(args)
        return [{"type": "text", "text": json.dumps(self.result)}]


class FakeLLM:
    """Asks for chunk 0 (with a wrong company), then writes the summary."""

    def __init__(self):
        call = {"name": "get_section", "args": {"company": "WRONG", "chunk": 0}, "id": "c1"}
        self.replies = [AIMessage("", tool_calls=[call]), AIMessage("A risk [new:mdna:0]")]

    async def ainvoke(self, messages):
        return self.replies.pop(0)


def fake_session(tools):
    @asynccontextmanager
    async def session():
        yield tools

    return session


def run_node():
    return asyncio.run(researcher.researcher_node({"sub_tasks": [TASK], "next_task": 0}))


def test_pick_filing():
    assert researcher._pick_filing(FILINGS, "latest")["accession_number"] == "new"
    assert researcher._pick_filing(FILINGS, "previous")["accession_number"] == "old"
    assert researcher._pick_filing(FILINGS, 2025)["accession_number"] == "old"
    assert researcher._pick_filing(FILINGS, 2001) is None
    assert researcher._pick_filing(FILINGS[:1], "previous") is None


def test_reads_a_chunk_and_records_the_source(monkeypatch):
    get_section = FakeTool(
        "get_section",
        {"status": "ok", "chunk": 0, "total_chunks": 3, "text": "full text", "url": "u"},
    )
    list_filings = FakeTool("list_filings", {"status": "ok", "filings": FILINGS})
    monkeypatch.setattr(researcher, "mcp_tools_session", fake_session([list_filings, get_section]))
    llm = FakeLLM()
    offered = []
    monkeypatch.setattr(researcher, "_build_llm", lambda tools: offered.extend(tools) or llm)

    update = run_node()

    assert list(offered[0]["input_schema"]["properties"]) == ["chunk"]
    finding, source = update["findings"][0], update["sources"][0]
    assert get_section.calls[0]["company"] == "AAPL"
    assert get_section.calls[0]["accession_number"] == "new"
    assert (source.id, source.snippet) == ("new:mdna:0", "full text")
    assert finding.status == "ok" and finding.source_ids == ["new:mdna:0"]
    assert "Read 1 of 3 chunks" in finding.summary
    assert update["next_task"] == 1


def test_server_down_fails_without_a_model_call(monkeypatch):
    monkeypatch.setattr(researcher, "mcp_tools_session", fake_session([]))
    monkeypatch.setattr(researcher, "_build_llm", lambda tools: 1 / 0)

    update = run_node()

    finding = update["findings"][0]
    assert finding.status == "failed" and finding.error
    assert "division" not in finding.error
    assert update["next_task"] == 1


def test_bad_chunk_keeps_earlier_ones_and_loop_is_capped(monkeypatch):
    class FlakyTool(FakeTool):
        async def ainvoke(self, args):
            if args["chunk"] == 1:
                return [{"type": "text", "text": "Error executing tool get_section: boom"}]
            return await super().ainvoke(args)

    class GreedyLLM:
        """Never stops asking; its one bit of text cites a made-up source."""

        turns = 0

        async def ainvoke(self, messages):
            self.turns += 1
            call = {"name": "get_section", "args": {"chunk": min(self.turns - 1, 1)}, "id": "c"}
            return AIMessage("", tool_calls=[call])

    get_section = FlakyTool(
        "get_section", {"status": "ok", "total_chunks": 3, "text": "t", "url": "u"}
    )
    list_filings = FakeTool("list_filings", {"status": "ok", "filings": FILINGS})
    monkeypatch.setattr(researcher, "mcp_tools_session", fake_session([list_filings, get_section]))
    llm = GreedyLLM()
    monkeypatch.setattr(researcher, "_build_llm", lambda tools: llm)

    update = run_node()

    finding = update["findings"][0]
    assert llm.turns == researcher.MAX_MODEL_TURNS
    assert finding.status == "failed" and finding.source_ids == ["new:mdna:0"]
    assert [s.id for s in update["sources"]] == ["new:mdna:0"]


def test_made_up_source_id_is_removed(monkeypatch):
    get_section = FakeTool(
        "get_section", {"status": "ok", "total_chunks": 1, "text": "t", "url": "u"}
    )
    list_filings = FakeTool("list_filings", {"status": "ok", "filings": FILINGS})
    monkeypatch.setattr(researcher, "mcp_tools_session", fake_session([list_filings, get_section]))
    llm = FakeLLM()
    llm.replies[1] = AIMessage("Real [new:mdna:0], fake [new:mdna:7]")
    monkeypatch.setattr(researcher, "_build_llm", lambda tools: llm)

    summary = run_node()["findings"][0].summary

    assert summary == "Real [new:mdna:0], fake [unknown source]"


def test_named_year_is_recorded_on_the_finding(monkeypatch):
    monkeypatch.setattr(researcher, "mcp_tools_session", fake_session([]))
    task = TASK.model_copy(update={"period": 2025})

    update = asyncio.run(researcher.researcher_node({"sub_tasks": [task], "next_task": 0}))

    finding = update["findings"][0]
    assert (finding.company, finding.period, finding.section) == ("AAPL", 2025, "mdna")
