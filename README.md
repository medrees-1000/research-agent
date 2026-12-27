# Research Agent

## Problem statement
TODO: one paragraph. Who uses this, and what shape of question does it answer?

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
