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
Starting shape; redraw it to match your graph.

```mermaid
flowchart TD
    START --> planner
    planner -->|no sub-tasks| insufficient[insufficient input] --> END
    planner -->|sub-tasks| researcher
    researcher -->|MCP| server[(MCP server)]
    researcher --> synthesizer
    synthesizer -->|missing info, once| planner
    synthesizer --> END
```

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
TODO: server, why, tool schemas.

## Job model
TODO

## Eval results
TODO

## Tradeoffs
TODO

## Loom
TODO
