# Research Agent

## Problem statement
Analysts at a professional services firm spend about 4 hours a day on early-stage
research before deliverable work can begin. For US public companies, much of that is
finding the right SEC filing, locating the relevant section, comparing it with the
previous year and noting where each fact came from.

This system takes a research question about a US public company and returns a short
report in which each claim cites the filing and section it came from. When the
filings don't answer the question, it says so.

It is a first pass for an analyst to check. It does not give investment advice.

## Architecture
Planned design. Research agents run one after another first, in parallel later.

```mermaid
flowchart TD
    START --> planner
    planner -->|first visit, no sub-tasks| insufficient[insufficient input]
    insufficient --> END
    planner -->|sub-tasks| researcher[research agent]
    planner -->|second visit, nothing new| synthesizer
    researcher -->|tasks remain| researcher
    researcher -->|all tasks done| synthesizer
    researcher <-->|tool calls| server[(MCP server)]
    synthesizer -->|something fetchable is missing, once| planner
    synthesizer --> END
```

- **Planner:** up to 4 sub-tasks. On a second visit, up to 2 more, only for what is missing.
  It asks for `latest`, `previous` or a named year; the research agent resolves that
  against the SEC filing list, so the LLM never guesses which filings exist.
- **Research agent:** one sub-task per step, at most 5 tool calls, 60-second limit,
  one retry. Records `ok`, `failed` or `not found`.
- **Synthesizer:** writes the cited report. With no sources, returns a fixed message
  listing what failed, without calling the LLM.
- **All first-visit tasks failed:** no trip back to the Planner; report the errors.

## Setup
Requires Python 3.11+, [uv](https://docs.astral.sh/uv/) and Docker.

```bash
uv sync
cp .env.example .env   # then fill in the keys
uv run pytest
uv run uvicorn app.main:app --reload
curl localhost:8000/healthz
```

Docker:

```bash
docker build -t research-agent .
docker run --env-file .env -p 8000:8000 research-agent
```

## Usage
TODO

## MCP integration
Custom stdio server, [tools/mcp_server.py](tools/mcp_server.py), with two SEC-specific tools.
General search and fetch tools were rejected: they return noise and let the model fetch any URL.

| Tool | Input | Returns |
|---|---|---|
| `list_filings` | `company` (ticker) | `status`, `filings[]`: `accession_number`, `fiscal_year`, `period_end`, `filed`, `url` |
| `get_section` | `company`, `accession_number`, `section` (`risk_factors` or `mdna`), `chunk` (from 0) | `status`, `accession_number`, `section`, `url`, `chunk`, `total_chunks`, `text` |

The server cuts out the section, so whole filings never reach the model. Sections come in
20,000-character chunks. `status: not_found` means SEC has no such item; network and parsing
failures are MCP errors.

## Job model
TODO

## Eval results
TODO

## Tradeoffs
TODO

## Loom
TODO
