---
name: project-status
description: Project concluded 2026-07-17 — rating found to be the wrong tool for cubing; do not resume without reading the CLAUDE.md addendum
metadata:
  type: project
---

**Do not resume this project's Phase 2+ work.** As of 2026-07-17 it was
deliberately stopped, not paused. Full reasoning is in `CLAUDE.md`'s "Addendum
(2026-07-17): why this project was stopped" — read that before doing anything
else here.

Short version: Elo-family ratings (Elo, Glicko, TrueSkill, OpenSkill) exist to
extract a skill estimate from noisy, discrete outcomes in a domain with no
direct skill measurement, and to track genuine *form volatility* (a chess
player's real strength swinging over months — the concrete example used was
Gukesh D dropping from world rank 3 to 26 after winning the World
Championship, and beating rank-2/rank-3 players as a rank-13 entering the
Candidates). Cubing has neither problem: an average-of-5 is already a
low-noise, near-deterministic measurement that predicts round outcomes
reliably on its own, and cubing skill is a sticky motor skill, not
form-volatile — competitors return near their old level after time off in
days, not months, and "regression" mostly doesn't happen (being overtaken by
others improving does). A correlation check between this project's OpenSkill
rating and WCA's official average time confirmed it empirically: world
Spearman ρ = −0.495 across all rated competitors, strengthening only to
≈−0.83 even for the most established (≥50 rounds played) — most of the
population's "rating" was tracking participation count, not speed, i.e. the
field-access bias the project's own Core Design Decisions had already flagged
as a known limitation turned out to be severe enough to undermine the whole
premise, not just caveat it.

Phases 0 and 1 (`todo.md`) are complete and the code works —
`analysis/pipeline.py` (chronological Plackett-Luce replay) and
`analysis/report.py` (searchable/filterable HTML leaderboard) are both
functionally sound. They're just answering a question, in this domain, that
wasn't worth answering. [[project_phase3_prediction]] (this project's original
inspiration, from the sibling project's brainstorming) should be read
alongside this update if it's ever cited again — the design it proposed was
actually built and tested, and didn't hold up.

**Why:** User raised, across several turns, the objection that cubing already
has an objective low-noise measurement (time) and doesn't have chess's kind of
single-event unpredictability, so a chain-of-results rating adds a category of
value chess needs and cubing doesn't — then asked for the reasoning and the
supporting correlation data to be written up as a `CLAUDE.md` addendum and for
the project to stop there.

**How to apply:** If a future session or collaborator proposes rating cubers
again, point them at the `CLAUDE.md` addendum first. Any new proposal needs to
explain what's different about it that avoids both arguments there (the
volatility argument and the field-access argument) — not just re-attempt the
same approach.
