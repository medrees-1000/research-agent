# Handoff (last updated 2026-12-28)

Read this first, then continue from "Next step".

## How we work
- Simplest terms. Define jargon when used. Say "research agent", not "Researcher".
- Before each piece: options with pros and cons, a recommendation, then grill me and
  push back on weak reasons (the `grilling` skill). I answer with a short "because".
- One file or node at a time. Mostly I write from a skeleton (signatures, TODOs, tests)
  and you review with hints (`review-mine` skill). You fix code when I ask you to.
- Split: I write state, schemas, agent nodes, routing, MCP client, API routes and job model.
  You write EDGAR fetching and parsing, config and logging, Dockerfile, eval runner
  plumbing and test fixtures, then walk me through it.

## Decisions
| Decision | Rejected | Why |
|---|---|---|
| Research agents run one by one first, then in parallel | Parallel from day one | Easier to debug; later compare both with a stuck agent |
| Loop through sub-tasks in the graph | A Python `for` loop in one node | Each task is visible in the trace; parallel becomes a wiring change |
| Planner: at most 4 sub-tasks, 2 more on the second visit | No limit; a fresh 4 | Caps cost, waiting and SEC requests |
| Code assigns sub-task ids | The LLM | The LLM could repeat ids across visits |
| Sub-task has `company`, `period`, `section` | A sentence only | Every 10-K lookup needs all three |
| `period` is `latest`, `previous` or a year, resolved by the research agent | Date in the prompt; Planner looks up filings | The LLM should not guess which filings exist |
| Planner LLM failure: one retry, then the job is `failed` | Treat as zero sub-tasks | Our failure must not be blamed on the user |
| Research agent: LLM picks tools, at most 5 calls, 60 s limit, one retry | Fixed call order; three retries | Adapts to misses without looping or burning tokens |
| Findings are `ok`, `failed` or `not_found` | One error state | Retrying only helps a failure |
| Back to the Planner once, only for something fetchable that is missing | Only on failure | Also catches a bad plan |
| All tasks failed: no trip back | Always try again | The cause is likely shared (server down, bug) |
| Second visit plans only what is missing; earlier findings are kept | Start over | Saves tokens and time |
| Second visit with no new tasks goes to the Synthesizer | "Insufficient input" | Keeps the results already fetched |
| No sources: fixed message, no LLM call | Let the LLM write anyway | Nothing to cite, so it could make things up |
| No human in the loop in v1 | Pause and resume | Not required; possibly revisit with parallel |
| SEC-specific MCP tools | Generic search and fetch | Less noise, no arbitrary URLs |
| Server code cuts out the section | Send the whole 10-K to the LLM | Token cost |
| Sections come in chunks | Truncate | A cut-off risk could look removed |
| `not_found` is a normal result; broken requests raise | Everything raises | The agent can tell the two apart |

## State of the code (16 tests pass)
- Done: `agents/schemas.py`, `app/state.py`, `agents/planner.py`, `app/graph.py`,
  `tools/mcp_server.py`, `tools/mcp_client.py`.
- Stubs: `agents/researcher.py`, `agents/synthesizer.py`, the research and job routes in `app/main.py`.
- Not yet tried against the real services: the Planner's model call and the server's SEC requests.
- Uncommitted: the MCP server, client, their tests, config, `.env.example`, README.

## Next step
The research agent. Open question, not yet answered: if the MCP server is down
(`mcp_tools_session()` yields `[]`), record `failed` or `not_found`, and call the LLM or not?
Still to settle: how `latest`/`previous` is resolved and how `Source`s are collected.
Then write the skeleton. Notes for it:
- It must advance `next_task`, or the graph repeats the same task until the recursion limit.
- Use `mcp_tools_session()`; the `load_tools` mentioned in the stub's TODO no longer exists.

Open small items:
- The Planner prompt does not say a comparison needs both `latest` and `previous`.
- I still owe an answer: with `max_retries=0` plus `with_retry`, what is retried, and when is retrying pointless?
- I need to add `SEC_USER_AGENT` to `.env`; then try one real company.
- LangSmith rejected my key (401) when last tried.

After that: Synthesizer, API and job model, logging, tracing, golden set and runner,
Docker check, README, notes, parallel switch.
