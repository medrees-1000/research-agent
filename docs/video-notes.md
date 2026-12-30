# Facts for my video (measurements and what happened; the script is mine to write)

## Decisions that testing changed or confirmed
- Research agent stopped early: in the baseline eval, 8 sections were left unread although 5 calls
  were allowed. A three-line prompt change took this to 0, so the model still chooses its tool calls.
  Partly read reports went from 6 to 2, re-researched from 4 to 2, run time 649 s to 606 s.
- I chose sentences for `missing` and said I would add a code check if testing showed the need. It did:
  partly read sections were listed as missing and researched again. The Planner now skips them.
- Synthesizer: Haiku and Sonnet both passed 10/11. Haiku costs a twentieth per token but asked for
  re-research more often (4 reports against 2). Run time 649 s against 578 s. One run each.
- 5-call limit: only sections longer than 5 chunks are still partly read (Nvidia risks, Pfizer MD&A).

## Problems found only by running it
- The research agent's summary claimed it had chosen the filing itself. Fix: the tool takes only `chunk`.
- The LangSmith key failed until the endpoint matched my account's region (AWS US).
- Pfizer 2019 and 2020 10-Ks are outside the recent filings list; the 2021 filing still gave both figures.
- JPMorgan MD&A is not found by our section extraction (cause not checked).

## The eval
- 11 questions; code counts cited sources, a Sonnet judge decides whether each point is covered.
- q9 (Nvidia) failed in every run. One point was not something the question asked (removed after seeing
  the results, say so). The other: the report gave data center growth but not that it drove growth.
- Still to do: check the judge's verdicts against my own.
- Judge check 1 (q9, data center): I agree with the judge. A figure for one part (Data Center +68%)
  does not tell the reader it caused the company's growth; the report has to say so.
- Scores vary between runs: q8 and q9, run 3 times each on the same code, each passed 2 of 3.
  So a one-run difference of a question or two (9/11 against 10/11) does not show a change helped or hurt.
  What did change clearly: early stopping 8 to 0, re-researched reports 4 to 0.
- Claude's mistake: a temporary script named h2.py shadowed a Python library, so later runs silently
  re-applied an old edit and duplicated rows in the handoff (also worth a CLAUDE_CODE_NOTES line).
- Docker check found two bugs that local runs hid: a space after `=` in .env reached SEC as part of the
  header (python-dotenv strips it, docker --env-file does not), and the raw error, with the contact
  details in it, was returned in the report. Errors now stay in the logs.
