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
| Retry one model call (`max_retries=0`) | Retry the whole sub-task | Keeps chunks already read. **Claude's choice; I have not confirmed it** |

## State of the code (21 tests pass)
- Done: schemas, state, Planner, routing, MCP server and client, research agent (`agents/researcher.py`).
- Stubs: `agents/synthesizer.py`, the research and job routes in `app/main.py`.
- Tried for real: Planner, research agent (Apple Risk Factors, about 23 s), SEC, LangSmith.
- LangSmith account is on AWS US: `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com`.

## Measured (latest 10-K, chunks of 20,000 characters)
| Company | Risk Factors | MD&A |
|---|---|---|
| AAPL | 5 | 1 |
| MSFT | 5 | 3 |
| JPM | 6 (over the 5-call limit) | not found by our code; cause not checked |

## Next step
The Synthesizer. Options first, then the skeleton.

Open small items:
- The Planner prompt does not say a comparison needs both `latest` and `previous`.
- I still owe an answer: with `max_retries=0` plus `with_retry`, what is retried, and when is retrying pointless?
- Loom question to practise: "If the fourth chunk fails, what happens to the first three?"
- A 60-second timeout still loses everything read for that sub-task.
- The source check proves an id exists, not that the chunk supports the claim.
- JPM MD&A: check why, or list it as a limitation in the README.
- LangSmith notice: the old run-query endpoint ends 2027-02-15. No project code uses it; use `client.runs.query()` if we ever read traces.

After that: API and job model, logging, trace screenshot, golden set and runner,
Docker check, README, notes, parallel switch.
