---
name: skeleton
description: Draft a skeleton (signatures, types, docstrings, TODO hints) for a file or function so the user can fill it in. Use when asked to scaffold, stub or outline code.
---

Target: $ARGUMENTS

1. Read the related files and `docs/requirements.md`.
2. Write signatures, type hints, docstrings (inputs, outputs, failure behaviour) and numbered TODOs.
3. Leave logic as `raise NotImplementedError`. No hidden implementations in comments.
4. Add one or two tests in `tests/` that describe the expected behaviour, using fakes for the LLM and MCP.
5. End with: what to implement first, and one design question for the user to decide.
