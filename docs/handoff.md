# Handoff (last updated 2026-12-29)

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
| MCP server down: `failed`, no model call | `not_found`; calling the model with no tools | Our failure, not SEC's; no cost, no unsourced answer |
| Code picks the filing for `latest` / `previous` / year | The model picks | A wrong year would look like success and never be retried. Revisit if picks look odd |
| Code creates `Source`s from chunks, id `accession:section:chunk` | The model reports its sources | It cannot invent ids |
| Keep the 5-call limit; record "Read X of Y chunks" | Code reads every chunk | Revisit after testing if risks are missed |
| Synthesizer gets the research agent's summary; sources keep full text | Send all chunk text | Cheaper; switch if the summary drops risks |
| Model is offered a tool with `chunk` only | Offer the real tool and overwrite the arguments | The model wrongly reported it had chosen the filing |
| Retry one model call (`max_retries=0`) | Retry the whole sub-task | Keeps chunks already read; if it still fails after a retry, the cause is probably something else |
| Bad citation: remove the id; drop a claim with none left and record it | Keep as "unverified"; ask the model to rewrite | Every claim stays cited. Measure drops first, add a retry if good points are lost |
| `missing` is written by the model as sentences, limited by the prompt | Code lists failures; structured fields checked by code | The model can catch a bad plan; one trip caps a mistake. Add the code check if it asks for useless things |
| `Finding` records company, period, section | Leave the sub-task id only | The report must be readable by a person |
| Code writes the report's `message` (limitations, dropped claims, no answer) | The model writes it | The model cannot leave a limitation out |
| Synthesizer uses `method="json_schema"` | Forced tool calling | Not fully supported with thinking on the Synthesizer model |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| `POST /research` returns a job id (202); `BackgroundTasks` runs it | Wait for the report; a job queue | A run takes about a minute. A restart loses running jobs |
| Jobs kept in memory | SQLite | Not required; the store is behind three methods |
| At most 2 jobs run at once | No limit | Caps spend rate and load on SEC; the rest stay `queued` |
| Eval: code counts sources, a model (Sonnet) judges the points | Keyword lists; code only | Scales to more questions and gives reasons I can discuss |
| Synthesizer on Haiku | Sonnet | Same pass rate (10/11) at a twentieth of the token price; asks for re-research more often |

## State of the code (42 tests pass)
- Done: the whole graph, MCP server and client, API, job store, request logging.
- Eval: `eval/run_eval.py` and 11 questions in `eval/golden_set.yaml` (my questions; Claude drafted the expected points).
- One real question through the API: `done` in 71 s, 9 claims.
- LangSmith account is on AWS US: `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com`.

## Measured
First full run, "How did Apple's risks change from last year?": 64 s (Planner 1.4, research
28.5 + 21.9, Synthesizer 11.9). Haiku 61k in / 13k out; Sonnet 8.4k in / 1.6k out.
8 claims, none dropped, no trip back. AI and supply changes match the filing text.

| Latest 10-K, chunks of 20,000 characters | Risk Factors | MD&A |
|---|---|---|
| AAPL | 5 (previous year 4) | 1 |
| MSFT | 5 | 3 |
| JPM | 6 (over the 5-call limit) | not found by our code; cause not checked |

## Baseline eval (2026-12-29, one run each)
| Writer | Passed | Run time | Partly read | Researched again |
|---|---|---|---|---|
| Haiku | 10/11 | 649 s | 6 reports | 4 |
| Sonnet | 10/11 | 578 s | 5 reports | 2 |

Both failed q9 (Nvidia, supply and lead-time risk). Details in `eval/results-*.json`.
I have not yet checked the judge's verdicts against my own.

## Next step
Fix, one change at a time, re-running the eval after each:
1. The research agent stops before reading the whole section. Trying a prompt change first;
   if it still stops early, code reads the chunks itself.
2. The Synthesizer lists partly read sections as `missing`, so they are researched again.

Open small items:
- Speed: try parallel research agents first, then consider caching (Anthropic prompt caching
  for re-sent chunks; saved findings for repeat questions). SEC fetching is only about 1-2 s.
- The trip back to the Planner and the dropped-claim path have not happened in a real run.
- The Planner prompt does not say a comparison needs both `latest` and `previous` (it did in the first run).
- I still owe an answer: with `max_retries=0` plus `with_retry`, what is retried, and when is retrying pointless?
- Loom question to practise: "If the fourth chunk fails, what happens to the first three?"
- A 60-second timeout still loses everything read for that sub-task.
- The source check proves an id exists, not that the chunk supports the claim.
- JPM MD&A: check why, or list it as a limitation in the README.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- SEC request spacing is per MCP server process; 2 jobs together could briefly pass 10/s. A wider `MIN_REQUEST_GAP` (0.25) would cover it.
- LangSmith: the old run-query endpoint ends 2027-02-15. No project code uses it; use `client.runs.query()` if we ever read traces.

After that: trace screenshot, Docker check, README, notes, parallel switch.
