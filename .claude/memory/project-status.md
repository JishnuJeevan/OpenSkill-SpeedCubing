---
name: project-status
description: Current project status and next step as of 2026-07-16 — Phase 0 complete, pick up at Phase 1 in todo.md
metadata:
  type: project
---

As of 2026-07-16: Phase 0 ("Understand OpenSkill", `todo.md`) is complete and
checked off. `openskill` v6.0.0 is installed in `.venv/` (see
[[workflow-python-env]]) — nothing else installed, no pipeline code written yet.
Data (WCA public export, both `.tsv` and `.sql` forms) is already downloaded into
`data/`.

Phase 0 session covered: the mu/sigma/ordinal mechanic; a worked 5-competitor,
two-competition example run through the real library; tracing the actual
`_compute` internals (`beta`, `tau`, `c`, omega/delta) to show exactly where
mu/sigma numbers come from, not just citing the paper; confirming OpenSkill has
no Glicko-style inactivity/calendar-time decay (accepted as-is — a returning
competitor's rating just corrects via results). A new design-rationale section,
"Why build a rating system at all, when cubing has objective times," was added to
`CLAUDE.md`'s Core Design Decisions, addressing why win/loss-based rating adds
something raw times can't (answers "have you beaten this person," which times
across different competitions can't) — this is the project's core justification
and worth keeping current if it's ever revisited.

**Why:** User asked to stop for the session right after confirming understanding
of Phase 0, explicitly deferring Phase 1 pipeline work to next time.

**How to apply:** When resuming this project, start at Phase 1 in `todo.md`
(`analysis/pipeline.py` — load `results`/`competitions`/`persons`/`events`, sort
chronologically, replay through `PlackettLuce`). See [[workflow-analysis-first]]
for how open design decisions (tie handling, cold-start prior, tunable knobs)
should be handled once Phase 1 starts, and [[feedback-rigor-over-approximation]]
for how to explain any new mechanics that come up along the way.
