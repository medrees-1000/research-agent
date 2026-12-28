# Research Agent (Integration, Agents & Orchestration checkpoint)

Multi-agent research workflow: question -> Planner -> Researcher(s) -> Synthesizer -> cited report.
Full requirements: @docs/requirements.md

## Domain

Company research on US public companies, using SEC EDGAR filings as the main source.

- Scope for v1: a few companies, annual reports (10-K), a couple of sections
  (start with Risk Factors and Management's Discussion and Analysis).
- Example question: "What risks does the company report, and how did they change from last year?"
- Every claim cites a source ID that includes the filing's accession number and section.
- If the filings don't answer the question, say so. No investment advice.
- EDGAR needs no API key, but requests must send a User-Agent identifying me.
  Respect its rate limits and read the contact value from an env var.

## How to work with me

I am building this to learn it and must defend it on video. Default to **skeleton mode**:

- Give signatures, types, docstrings and numbered `TODO` hints. Leave bodies as `raise NotImplementedError`.
- Write a full implementation only when I say "implement" for a specific file or function.
- Do one file or one graph node at a time. Explain the design choice and one alternative in a few lines.
- When I ask for a review, point at problems and suggest a direction. Do not rewrite my code unasked.
- Never write or draft `exam-answers.md`. The course forbids LLM-generated answers.
- When I correct you, or you got something wrong, suggest a line for `CLAUDE_CODE_NOTES.md`.

## Stack (locked)

Python 3.11+, uv, LangGraph, LangChain, FastAPI, MCP, LangSmith.

## Commands

- Install: `uv sync`
- Run API: `uv run uvicorn app.main:app --reload`
- Test: `uv run pytest`
- Eval: `uv run python eval/run_eval.py` (API must be running; costs API credits)
- Docker: `docker build -t research-agent .` then `docker run --env-file .env -p 8000:8000 research-agent`

## Layout

- `app/` FastAPI service, graph, state, job store, config
- `agents/` planner, researcher, synthesizer, shared schemas
- `tools/` MCP server and MCP client wiring
- `eval/` golden set and runner
- `tests/` offline tests (no real LLM or network calls)

## Rules

- At least one tool is reached over MCP. Never import a tool function from `tools/mcp_server.py` into an agent.
- Keep `mcp<2`: `langchain-mcp-adapters` does not support MCP SDK 2.x.
- In the stdio MCP server, never `print()` to stdout (it carries the protocol). Log to stderr.
- Tool errors are caught and recorded in state. One failed sub-task must not kill the run.
- Citations refer to source IDs collected by researchers, never free text.
- Any loop in the graph has a hard iteration cap.
- Model names come from env vars through `app/config.py`.
- Never read, print or commit `.env`.
- For library APIs, check current docs rather than relying on memory.
