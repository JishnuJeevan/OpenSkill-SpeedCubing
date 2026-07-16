# TODO

Step-by-step plan. Phase 2 (website) is intentionally not planned yet — comes after
the analysis below is validated, per `CLAUDE.md`.

## Phase 0 — Understand OpenSkill (no code)

- [x] Confirm the mental model: OpenSkill's `PlackettLuce` *is* the formula (unlike
      the sibling project, we are not deriving one from scratch). Each competitor has
      `mu` (skill estimate) and `sigma` (uncertainty). `.rate()` takes one round's full
      finishing order and updates everyone in that round at once. Confirmed in-chat
      2026-07-16 via a worked 5-competitor/2-competition example run through the
      real library (not hand-derived), plus tracing the actual `_compute` internals
      (beta, tau, c, omega/delta) for one round to see exactly where mu/sigma numbers
      come from. Also settled: no calendar-time/inactivity decay exists in OpenSkill
      (unlike Glicko) — accepted as-is, a returning competitor's rating corrects via
      results, not a decay heuristic.
- [x] Install the library (`pip install openskill`) and read through `openskill.me`
      docs enough to know: how `Rating` objects work, what `.rate()` expects as input
      (list of teams-of-one, ordered/ranked), and what the tunable params
      (`mu`, `sigma`, `beta`, `tau`, `limit_sigma`) do at a high level. Deep parameter
      tuning is explicitly deferred to the analysis phase (decided in-chat
      2026-07-15) — don't hand-pick values yet. Installed 2026-07-16 (v6.0.0) in
      `.venv/`.

## Phase 1 — Build the initial pipeline (best-guess defaults, to be validated)

- [ ] `analysis/pipeline.py`: load `results`, `competitions`, `persons`, `events`
      from `data/` (TSV), sort rounds chronologically per event, replay round-by-round
      through `PlackettLuce`, tracking each competitor's (mu, sigma) over time.
- [ ] Encode these design points with a placeholder/default choice, each flagged for
      the analysis phase to confirm or revise (same iterate-from-real-data process as
      the sibling project's `report.md`):
  - **Tie handling** — pass `pos` straight through as OpenSkill's rank list
      (equal `pos` = tie) as a starting default; decided in-chat 2026-07-15 to
      validate this via analysis rather than reasoning it out upfront.
  - **Cold start prior** — CLAUDE.md already decided *what kind* of prior
      (global per-event population prior, not field-specific, not cross-event); the
      actual numeric mu0/sigma0 per event still need deriving from data (Phase 2).
      Use library defaults as placeholder until then.
  - **Tunable knobs** (`beta`, `tau`, `limit_sigma`) — start with library defaults,
      only touch if Phase 2 validation shows a clear problem.
- [ ] Output: a per-competitor, per-event (mu, sigma) history (or at least final
      snapshot) that the analysis notebooks can consume.

## Phase 2 — Analysis / validation (mirrors the sibling project's proven approach:
data first, adjust design decisions based on findings — see `docs/report.md`)

- [ ] **01 — Validate against WCA's official ranking.** Run the replay for 3x3x3
      (largest dataset, most name-recognizable competitors). Compare resulting
      mu-based rating order against WCA's own `world_rank` (Spearman correlation,
      top-N overlap) — same ground-truth method the sibling project used throughout.
- [ ] **02 — Tie handling.** Compare "pos-ties-as-OpenSkill-ties" against alternative
      treatments (e.g., large DNF pileups in a round) and see which produces more
      sensible / better-correlated ratings.
- [ ] **03 — Field-access bias check.** Confirm (not assume) whether the known
      structural limitation — a fast competitor capped by weak opposition — shows up
      concretely in OpenSkill ratings, the way it did for Tanish Dhiman / Yiheng Wang
      in the sibling project's accumulation-based rating.
- [ ] **04 — Cold-start / population-prior.** Derive actual per-event global mu0/sigma0
      from the data and validate that early-history ratings look reasonable with it.
- [ ] **05 — Parameter tuning (only if needed).** If 01's correlation looks off,
      revisit `beta`/`tau`/`limit_sigma` and re-validate — not before.
- [ ] Repeat the validated 3x3x3 approach for remaining events once it looks right.

## Phase 3 — Website

Deferred. Not planned until Phase 2 is validated.
