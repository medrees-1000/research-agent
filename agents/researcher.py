"""Research agent: execute one sub-task using MCP tools.

Code picks the filing; the model only chooses which chunks to read and summarises them.
"""

import asyncio
import json
import logging
import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import ToolMessage, HumanMessage, SystemMessage

from agents.schemas import Finding, Source, SubTask
from app.config import RESEARCHER_MODEL
from app.state import ResearchState
from tools.mcp_client import mcp_tools_session

logger = logging.getLogger(__name__)

MAX_TOOL_CALLS = 5  # get_section calls per sub-task
TIMEOUT_SECONDS = 60  # for the whole sub-task
MAX_MODEL_TURNS = MAX_TOOL_CALLS + 2  # one call a turn, one refusal, one summary
SOURCE_ID = re.compile(r"[\w-]+:(?:risk_factors|mdna):\d+")


def _pick_filing(filings: list[dict], period: str | int) -> dict | None:
    """Choose a filing for `period`. `filings` is newest first.

    Returns None when there is no such filing.
    """
    if period == "latest":
        return filings[0] if len(filings) >= 1 else None

    if period == "previous":
        return filings[1] if len(filings) >= 2 else None
    if isinstance(period, int) and not isinstance(period, bool):
        for filing in filings:
            if filing.get("fiscal_year") == period:
                return filing
    return None


async def _call_tool(tool, args: dict) -> dict:
    """Run one MCP tool and return its result as a dict.

    A failed tool call does not raise: it returns a plain error sentence instead of JSON,
    so that case is turned into a RuntimeError here.
    """
    response = await tool.ainvoke(args)
    if not isinstance(response, list) or not response or not isinstance(response[0], dict):
        raise RuntimeError(f"Unexpected MCP tool response shape: {response!r}")
    
    text = response[0].get("text", "")
    if not isinstance(text, str):
        raise RuntimeError(f"Missing text payload in MCP tool response: {response[0]!r}")
    
    try:
        output = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(text) from exc  
    
    if not isinstance(output, dict):
        raise RuntimeError(f"Expected JSON object from MCP tool, got {type(output).__name__}")

    return output


def _build_llm(tools: list):
    """A model that can ask for `tools`, with one retry per call."""
    model = ChatAnthropic(model=RESEARCHER_MODEL, max_retries=0)
    model = model.bind_tools(tools)
    return model.with_retry(stop_after_attempt=2)


# What the model sees. Code supplies company, filing and section itself.
CHUNK_TOOL = {
    "name": "get_section",
    "description": "Read one chunk of the filing section chosen for you. Start at 0.",
    "input_schema": {
        "type": "object",
        "properties": {"chunk": {"type": "integer", "minimum": 0}},
        "required": ["chunk"],
    },
}

SYSTEM_PROMPT = (
    "You are a financial research assistant. Using the filing sections you read, "
    "list every distinct risk or key point. For each point, include a short exact "
    "quote and its source id (e.g. [accession:section:chunk]). Do not give "
    "investment advice. "
    "The company, filing and section are already chosen; you only pick chunk numbers. "
    "Read the whole section before you write: every result shows total_chunks, so keep "
    f"asking until you have chunks 0 to total_chunks - 1, up to {MAX_TOOL_CALLS} chunks. "
    "Do not summarise after only the first chunks. "
    "Reply with the points only, with no notes about tools or how you got the text."
)

async def _research(task: SubTask) -> tuple[Finding, list[Source]]:
    """Do one sub-task. May raise; researcher_node turns that into a failed Finding.

    Code picks the filing. The model asks for chunks, at most MAX_TOOL_CALLS, then writes a
    summary. Every chunk read becomes a Source, so the model cannot invent one.
    """
    # no tools means the server is down: fail without calling the model
    async with mcp_tools_session() as tools:
        tool_map = {t.name: t for t in tools}
        list_filings_tool = tool_map.get("list_filings")
        get_section_tool = tool_map.get("get_section")

        if not list_filings_tool or not get_section_tool:
            return (
                Finding(
                    sub_task_id=task.id,
                    company=task.company,
                    period=task.period,
                    section=task.section,
                    status="failed",
                    summary="",
                    source_ids=[],
                    error="MCP server unavailable: required tools missing.",
                ),
                [],
            )

        # code picks the filing, so the model cannot read the wrong year
        filings_payload = await _call_tool(list_filings_tool, {"company": task.company})
        filings = filings_payload.get("filings", [])
        filing = _pick_filing(filings, task.period)
        if not filing:
            return (
                Finding(
                    sub_task_id=task.id,
                    company=task.company,
                    period=task.period,
                    section=task.section,
                    status="not_found",
                    summary="",
                    source_ids=[],
                ),
                [],
            )

        accession = filing["accession_number"]

        # the model is offered only the chunk number
        llm = _build_llm([CHUNK_TOOL])
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=task.question),
        ]

        sources: list[Source] = []
        seen_source_ids: set[str] = set()
        total_chunks: int | None = None
        tool_calls_used = 0
        summary = ""
        tool_error: str | None = None

        # tool-calling loop with a hard cap
        for _ in range(MAX_MODEL_TURNS):
            reply = await llm.ainvoke(messages)
            messages.append(reply)

            tool_calls = getattr(reply, "tool_calls", None) or []
            if not tool_calls:
                summary = reply.text if hasattr(reply, "text") else str(reply.content)
                break

            # every call gets a reply, even after the limit
            for call in tool_calls:
                call_id = call["id"]
                call_name = call["name"]

                if tool_calls_used >= MAX_TOOL_CALLS:
                    messages.append(
                        ToolMessage(
                            content="limit reached, write your summary now",
                            tool_call_id=call_id,
                            name=call_name,
                        )
                    )
                    continue

                tool_calls_used += 1
                chunk = call.get("args", {}).get("chunk")
                if not isinstance(chunk, int):
                    chunk = 0

                try:
                    result = await _call_tool(
                        get_section_tool,
                        {
                            "company": task.company,
                            "accession_number": accession,
                            "section": task.section,
                            "chunk": chunk,
                        },
                    )
                except RuntimeError as exc:
                    logger.warning("get_section failed for %s: %s", task.id, exc)
                    tool_error = str(exc)
                    result = {"status": "error", "error": tool_error}

                if isinstance(result.get("total_chunks"), int):
                    total_chunks = result["total_chunks"]

                if result.get("status") == "ok":
                    chunk_text = result.get("text", "")
                    source_id = f"{accession}:{task.section}:{chunk}"
                    if source_id not in seen_source_ids:
                        seen_source_ids.add(source_id)
                        sources.append(
                            Source(
                                id=source_id,
                                accession_number=accession,
                                section=task.section,
                                url=result["url"],
                                snippet=chunk_text,
                            )
                        )

                    tool_content = json.dumps(
                        {
                            "source_id": source_id,
                            "status": "ok",
                            "text": chunk_text,
                            "total_chunks": result.get("total_chunks"),
                        },
                        ensure_ascii=False,  # \u2019-style codes cost extra tokens
                    )
                else:
                    tool_content = json.dumps(result)

                messages.append(
                    ToolMessage(
                        content=tool_content,
                        tool_call_id=call_id,
                        name=call_name,
                    )
                )

    # nothing read: "failed" if a tool broke, else "not_found"
    if not sources:
        return (
            Finding(
                sub_task_id=task.id,
                company=task.company,
                period=task.period,
                section=task.section,
                status="failed" if tool_error else "not_found",
                summary="",
                error=tool_error,
            ),
            [],
        )

    # the model may only cite chunks that were really read
    summary = SOURCE_ID.sub(
        lambda m: m[0] if m[0] in seen_source_ids else "unknown source", summary
    )
    status = "ok"
    if not summary.strip():
        status, tool_error = "failed", "The model did not write a summary."
    elif total_chunks is not None and len(sources) < total_chunks:
        summary = f"{summary.rstrip()}\n\nRead {len(sources)} of {total_chunks} chunks."

    return (
        Finding(
            sub_task_id=task.id,
            company=task.company,
            period=task.period,
            section=task.section,
            status=status,
            summary=summary,
            source_ids=[s.id for s in sources],
            error=tool_error,
        ),
        sources,
    )


async def researcher_node(state: ResearchState) -> dict:
    """Run the sub-task at `next_task`.

    Output: `findings` (one), `sources`, `next_task` (advanced even on failure).
    Never raises: errors and timeouts become a "failed" Finding.
    """
    next_task = state.get("next_task", 0)
    sub_tasks = state.get("sub_tasks") or []
    task = sub_tasks[next_task]
    try:
        finding, sources = await asyncio.wait_for(
            _research(task), timeout=TIMEOUT_SECONDS
        )
    except Exception as exc:
        logger.exception("Research sub-task %s failed", task.id)
        finding = Finding(
            sub_task_id=task.id,
            company=task.company,
            period=task.period,
            section=task.section,
            status="failed",
            summary="",
            source_ids=[],
            error=str(exc) or type(exc).__name__,
        )
        sources = []

    return {
        "findings": [finding],
        "sources": sources,
        "next_task": next_task + 1,
    }
