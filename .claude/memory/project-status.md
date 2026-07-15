---
name: project-status
description: Current project status and next step as of 2026-07-15 — pick up at Phase 0 in todo.md
metadata:
  type: project
---

As of 2026-07-15: `todo.md` (repo root) holds the full phased plan (Phase 0 —
understand OpenSkill; Phase 1 — build initial pipeline with placeholder defaults;
Phase 2 — validation notebooks against WCA `world_rank`; Phase 3 — website,
deferred). `.venv/` exists but is empty (see [[workflow-python-env]]). No pipeline
code has been written yet. Data (WCA public export, both `.tsv` and `.sql` forms) is
already downloaded into `data/`.

**Why:** User asked to stop for the session right after outlining the plan and
creating the venv, explicitly deferring installation and pipeline work to next time.

**How to apply:** When resuming this project, start at Phase 0 in `todo.md`
(install `openskill` into `.venv`, get familiar with the `PlackettLuce` API) before
writing any pipeline code. See [[workflow-analysis-first]] for how open design
decisions should be handled once Phase 1 starts.
