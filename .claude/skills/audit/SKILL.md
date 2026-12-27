---
name: audit
description: Compare the repo against the checkpoint requirements and report what is missing.
disable-model-invocation: true
---

Read `docs/requirements.md`, then inspect the repo. Output a table: requirement, status
(done / partial / missing), evidence (file path or command output). Do not mark anything done
without evidence. Do not edit files.
