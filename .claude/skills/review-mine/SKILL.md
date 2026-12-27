---
name: review-mine
description: Review code the user wrote themselves and give hints without rewriting it. Use when asked to review or check their implementation.
---

Target: $ARGUMENTS (default: uncommitted changes)

1. Read the code and run `uv run pytest`.
2. Report at most five findings, most serious first: file and line, what breaks, a hint.
3. Check especially: async misuse, state reducers, unbounded loops, swallowed errors, citation integrity.
4. Do not edit files.
5. Ask one question a reviewer might ask on the Loom about this code.
