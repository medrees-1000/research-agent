"""Synthesizer: findings -> cited report.

The model writes the claims and the missing list; code checks the citations and
adds the limitations, so the model cannot leave them out.
"""

import logging
import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from agents.schemas import Claim, Finding, Report
from app.config import SYNTHESIZER_MODEL
from app.state import ResearchState

logger = logging.getLogger(__name__)

NO_SOURCES_MESSAGE = "I could not get any filing text to answer this question."
NO_ANSWER_MESSAGE = "The filing text that was read does not answer this question."
_CHUNK_PROGRESS_RE = re.compile(r"Read (\d+) of (\d+) chunks\.$")

SYSTEM_PROMPT = """\
You are a financial research synthesizer. Write a concise, grounded Report from the provided filing summaries.
Rules:
- Every claim must cite source ids copied verbatim from the summaries.
- `missing` lists only what could still be fetched: Risk Factors or Management's Discussion from a 10-K. Each item names the company, the year and the section, e.g. "AAPL previous year Risk Factors". If nothing like that is missing, leave it empty.
- Never call a risk "removed" if a section was only partly read.
- If the filings do not answer the question, say so.
- Provide no investment advice.
- When the summaries say why a figure changed or what drove it, include that reason with the figure.
- Write about the filings themselves and never mention summaries. A topic you were not told about is not proof that a filing omits or removed it.
"""

def _source_id(source: object) -> str | None:
    if isinstance(source, dict):
        return source.get("id")
    return getattr(source, "id", None)


def _check_claims(claims: list[Claim], known_ids: set[str]) -> tuple[list[Claim], list[str]]:
    """Return (claims to keep, texts of dropped claims).

    TODO 1: remove every source id that is not in `known_ids`.
    TODO 2: a claim with no id left is dropped; keep its text for the second list.
            (Claim requires at least one id, so decide before building a new one.
            `claim.model_copy(update={...})` makes a changed copy.)
    """
    kept: list[Claim] = []
    dropped: list[str] = []
    
    for claim in claims:
        valid_ids = [sid for sid in claim.source_ids if sid in known_ids]
        if not valid_ids:
            dropped.append(claim.text)
            continue
        kept.append(claim.model_copy(update={"source_ids": valid_ids}))

    return kept, dropped



def _limitations(findings: list[Finding]) -> list[str]:
    """One sentence for each thing the reader should know was not fully read.

    TODO 3: a "failed" or "not_found" finding: name its company, period, section and
            status (plus `error` when there is one).
    TODO 4: a summary ending "Read X of Y chunks." was only partly read: say so.
    """
    notes: list[str] = []
    for finding in findings:
        status = finding.status
        if status in ("failed", "not_found"):
            base = (
                f"{finding.company} {finding.period} {finding.section} "
                f"was not retrieved (status: {status}"
            )
            if finding.error:
                base += f", error: {finding.error}"
            notes.append(base + ").")
            continue

        summary = finding.summary or ""
        match = _CHUNK_PROGRESS_RE.search(summary.strip())
        if match:
            read_chunks, total_chunks = int(match.group(1)), int(match.group(2))
            if read_chunks < total_chunks:
                notes.append(
                    f"{finding.company} {finding.period} {finding.section} "
                    f"was only partly read ({read_chunks} of {total_chunks} chunks)."
                )

    return notes

def _build_llm():
    """Return a model whose `ainvoke(messages)` gives back a `Report`."""
    base = ChatAnthropic(model=SYNTHESIZER_MODEL, max_retries=0)
    structured = base.with_structured_output(Report, method="json_schema")
    return structured.with_retry(stop_after_attempt=2)

async def synthesizer_node(state: ResearchState) -> dict:
    """Write the report. Returns `report` and `missing` (both replace old values).

    Input:  `question`, `findings`, `sources`.
    Failure: if the model still fails after the retry, let the exception out; the
             job runner marks the job failed.

    TODO 6: no sources: no model call. Report with no claims, and a message made of
            NO_SOURCES_MESSAGE plus the limitations. `missing` is [].
    TODO 7: otherwise send a system prompt and a user message holding the question,
            the summaries of the "ok" findings and the limitations. The prompt says:
              - every claim cites source ids copied from the summaries
              - `missing` lists only what could still be fetched: Risk Factors or
                Management's Discussion from a 10-K; otherwise leave it empty
              - never call a risk "removed" if a section was only partly read
              - if the filings don't answer the question, say so
              - no investment advice
    TODO 8: run _check_claims against the ids in `sources`; log each dropped claim.
    TODO 9: set report.message (replace whatever the model put there) to the
            limitations plus one line per dropped claim, including its text.
    """
    
    question: str = state["question"]
    findings: list[Finding] = state.get("findings") or []
    sources = state.get("sources") or []
    limitations = _limitations(findings)

    if not sources:
        message = "\n".join([NO_SOURCES_MESSAGE, *limitations])
        report = Report(claims=[], message=message, missing=[])
        return {"report": report, "missing": []}

    ok_summaries = [
        f"- [{f.company} | {f.period} | {f.section}] {f.summary}"
        for f in findings
        if f.status == "ok" and f.summary
    ]
    limitations_block = "\n".join(f"- {line}" for line in limitations) or "- None."
    summaries_block = "\n".join(ok_summaries) or "- None."

    user_content = (
        f"Question:\n{question}\n\n"
        f"Filing summaries:\n{summaries_block}\n\n"
        f"Limitations:\n{limitations_block}"
    )

    llm = _build_llm()
    report: Report = await llm.ainvoke(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=user_content)]
    )

    known_ids = {sid for s in sources if (sid := _source_id(s)) is not None}
    kept_claims, dropped_texts = _check_claims(report.claims, known_ids)

    for text in dropped_texts:
        logger.warning("Dropped claim with no valid source_ids: %s", text)

    # code says it, because the model's own message is replaced
    message_lines = [
        *([] if kept_claims else [NO_ANSWER_MESSAGE]),
        *limitations,
        *(f"Dropped uncited claim: {text}" for text in dropped_texts),
    ]
    final_message = "\n".join(message_lines)

    final_report = report.model_copy(
        update={
            "claims": kept_claims,
            "message": final_message,
        }
    )

    return {
        "report": final_report,
        "missing": list(final_report.missing),
    }
