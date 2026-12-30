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

**Scope:** annual reports (10-K) only, and two sections of them: Risk Factors and
Management's Discussion and Analysis (MD&A).

## Architecture
```mermaid
flowchart TD
    START --> planner
    planner -->|sub-tasks| researcher[research agent]
    planner -->|first visit, no sub-tasks| insufficient[insufficient input]
    planner -->|second visit, nothing new| synthesizer
    insufficient --> END
    researcher -->|tasks remain| researcher
    researcher -->|all tasks done| synthesizer
    researcher <-->|tool calls| server[(MCP server: SEC EDGAR)]
    synthesizer -->|something fetchable is missing, once| planner
    synthesizer --> END
```

| Agent | What it does | Limits |
|---|---|---|
| **Planner** | Turns the question into sub-tasks: company, period (`latest`, `previous` or a year) and section | 4 sub-tasks, 2 more on a second visit; never a section already read |
| **Research agent** | One sub-task per step. Code picks the filing; the model reads it in chunks and summarises | 5 chunks, 60 seconds, one retry per model call |
| **Synthesizer** | Writes the report from the summaries. Code removes unknown source IDs and records what was not read | One trip back to the Planner |

Each sub-task ends as `ok`, `failed` or `not_found`, so one failure does not stop the run.
With no sources at all, the Synthesizer returns a fixed message without calling the model.

## Setup
Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/), or Docker.

```bash
cp .env.example .env   # then fill it in
```

| Variable | Needed for |
|---|---|
| `ANTHROPIC_API_KEY` | All model calls |
| `SEC_USER_AGENT` | Your name and email. SEC requires it; no key needed |
| `LANGSMITH_API_KEY`, `LANGSMITH_ENDPOINT` | Tracing. The endpoint must match your account's region |
| `PLANNER_MODEL`, `RESEARCHER_MODEL`, `SYNTHESIZER_MODEL`, `JUDGE_MODEL` | Optional model choices |

In `.env`, use no quotes and no spaces around `=`.

Run locally:

```bash
uv sync
uv run uvicorn app.main:app --reload
```

Or with Docker:

```bash
docker build -t research-agent .
docker run --env-file .env -p 8000:8000 research-agent
```

Tests are offline (no model or network calls): `uv run pytest`

## Usage
Interactive docs are at <http://localhost:8000/docs>.

```bash
curl -X POST localhost:8000/research -H "content-type: application/json" \
  -d '{"question": "What risks does Apple report about tariffs?"}'
# 202 {"job_id": "…", "status": "queued"}

curl localhost:8000/jobs/JOB_ID
```

A finished job looks like this (shortened):

```json
{
  "job_id": "…",
  "status": "done",
  "report": {
    "claims": [{"text": "…", "source_ids": ["0000320193-26-000026:risk_factors:0"]}],
    "missing": [],
    "message": ""
  },
  "error": null
}
```

A source ID is `accession number : section : chunk`. `message` lists anything that
was not read in full.

| Route | Replies |
|---|---|
| `POST /research` | 202 with a job ID; 400 for an empty question or one over 500 characters |
| `GET /jobs/{job_id}` | 200 with the job; 404 if unknown |
| `GET /healthz` | 200 |

Every error has the shape `{"error": {"code": "…", "message": "…"}}`. Unexpected errors
give 500 with no internal details.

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

The research agent's model is offered only the `chunk` number. Code supplies the company,
filing and section, so it cannot read the wrong year.

## Job model
A job moves `queued` → `running` → `done` or `failed`. FastAPI `BackgroundTasks` runs it
inside the API process, and at most 2 run at once.

- `done` includes reports that say the question could not be answered.
- `failed` means something broke on our side; details go to the logs.
- Jobs are kept in memory, so a restart loses them.

The endpoint is asynchronous because a run usually takes between 20 seconds and 2 minutes.

Each request logs method, route, status, duration and job ID. Tool errors are logged
under the same job ID.

## Observability
LangSmith traces each run. Screenshots are in [traces/](traces/).

![One full run](traces/01-full-run.png)

## Eval results
[eval/golden_set.yaml](eval/golden_set.yaml) has 11 questions. I wrote the questions;
Claude drafted the expected points from the filings. Code counts the cited sources, and
a second model (Claude Sonnet) judges whether each point is covered.

```bash
uv run python eval/run_eval.py      # API must be running; costs API credit
uv run python eval/run_eval.py q1   # one question
```

| Version (Synthesizer model) | Passed | Total time | Sections left unread early | Reports that researched a section twice |
|---|---|---|---|---|
| Baseline (Sonnet) | 10/11 | 578 s | not measured | 2 |
| Baseline (Haiku) | 10/11 | 649 s | 8 | 4 |
| Prompt to read the whole section (Haiku) | 10/11 | 606 s | 0 | 2 |
| Skip sections already read, state causes (Haiku) | 9/11 | 595 s | 0 | 0 |

Read these with care:

- **Each row is one run, and scores vary.** The two questions that failed in the last row
  were run three more times each and passed 2 of 3.
- One expected point was removed from the Nvidia question after it failed, because the
  question did not ask for it. This affects the last row only.
- A pass does not prove every claim is supported by its source.
- The judge's verdicts have only been spot-checked.

What testing changed:

- The research agent often stopped after a few chunks. A prompt change fixed it, so the
  model still chooses what to read.
- Partly read sections were researched again. The Planner now skips them.
- The Docker check found a stray space in `.env` breaking SEC requests, and the raw error
  appearing in a report.

## Tradeoffs
| Choice | Gave up | Why |
|---|---|---|
| Research agents run one after another | Speed | Easier to debug; running them in parallel is future work |
| Code picks the filing | Model flexibility | A wrong year would look like success |
| The Synthesizer reads summaries, not full text | Some detail can be lost | Far fewer tokens |
| 5 chunks per section | Very long sections are partly read, and the report says so | Caps cost and time |
| Haiku for all three agents | Some writing quality | Same pass rate as Sonnet at a twentieth of the token price |
| In-memory jobs, no queue | Jobs are lost on restart | Simple; the store is three methods |

## Known limitations
- Only a company's most recent filings are listed, so some older 10-Ks are not found
  (Pfizer 2019 and 2020).
- JPMorgan's MD&A is not found by the section extraction.
- If a sub-task hits the 60-second limit, what it had read is lost.
- Source IDs are checked to exist, not to support the claim.
- SEC request spacing applies per job; two jobs together could briefly exceed SEC's rate limit.
