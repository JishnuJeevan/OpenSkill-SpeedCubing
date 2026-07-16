---
name: workflow-python-env
description: Use the project-local .venv (plain venv, not conda), and don't install packages into it without being asked
metadata:
  type: feedback
---

This project uses a plain Python `venv` at `.venv/` in the repo root (created
2026-07-15 with system Python 3.9.6), not conda, even though conda is available on
the user's system — chosen specifically to avoid flooding the user's main/global
environment with libraries. `openskill` (v6.0.0) was installed 2026-07-16, once the
user was actively working through Phase 0 examples that needed it — nothing else is
installed. Continue to install new packages only when the user is actively moving
to that step, not preemptively.

**Why:** User explicitly asked for an isolated env and specified venv over conda,
and asked that nothing be installed until requested.

**How to apply:** Activate with `source .venv/bin/activate` before installing or
running pipeline code. Confirm with the user before adding new dependencies if it's
not already an agreed-upon next step.
