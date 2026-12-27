# Checkpoint requirements (condensed)

## Build
- LangGraph `StateGraph`: Planner, at least one Researcher, Synthesizer. Inspectable state,
  explicit edges, at least one conditional edge (e.g. zero sub-tasks -> "insufficient input";
  missing information -> back to Planner once). Document the routing rule in comments.
- Planner output is constrained by a Pydantic schema.
- At least one tool goes through an MCP server. Custom server: document tool schemas in README.
  Server down or malformed output: catch, log, continue.
- FastAPI: `POST /research` (job_id or report), `GET /jobs/{job_id}`
  (queued/running/done/failed), `GET /healthz`. Pydantic models for every request and response.
  Status codes 200, 202, 400, 404, 500. Empty question -> 400. Structured errors, no stack traces.
  At least one defensible async endpoint.
- Log per request: route, status, duration, job_id, tool errors.
- LangSmith traces every agent run.
- Golden set of >= 5 self-written questions with expected structure, plus a runner that calls
  `/research` and prints a pass/fail rate. LLM-as-judge is acceptable.
- Dockerfile builds from a fresh clone. Keys come from env vars only.

## Repo contents
README.md (problem statement, Mermaid diagram, setup, usage, tradeoffs, eval results, Loom link),
`app/`, `agents/`, `tools/`, `eval/`, `traces/` (>= 1 LangSmith screenshot), Dockerfile,
`.env.example`, `CLAUDE_CODE_NOTES.md`, pinned dependencies.

## Not for Claude Code
`exam-answers.md` and the Loom walkthrough are mine alone.
