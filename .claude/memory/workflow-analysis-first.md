---
name: workflow-analysis-first
description: Defer OpenSkill parameter/design decisions to data validation notebooks rather than reasoning them out upfront
metadata:
  type: feedback
---

For open design questions in the OpenSkill pipeline — tie handling (equal `pos`
values), the numeric cold-start prior per event, and tunable knobs (`beta`, `tau`,
`limit_sigma`) — pick a reasonable placeholder default, build the pipeline, then let
a validation notebook against WCA's real `world_rank` data decide whether to revise
it. Do not spend time reasoning through the "right" value in the abstract before any
data has been run.

**Why:** User confirmed (2026-07-15) this is the same process used successfully for
the sibling project (`WCA-Rating-System-Design`), documented in `docs/report.md` —
e.g. DNF-mode, half-life, and N-parameter were all decided by running real data and
observing the effect, not by upfront reasoning. Explicitly requested this pattern be
repeated here rather than debating parameters before writing code.

**How to apply:** When building `analysis/pipeline.py` or any notebook, favor
"defaults now, validate later" over blocking on parameter selection. See
`todo.md` Phase 1/Phase 2 for the specific open decisions this applies to.
