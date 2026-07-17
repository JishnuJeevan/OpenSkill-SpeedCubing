# TODO

> **PROJECT CONCLUDED 2026-07-17 — see `CLAUDE.md`'s "Addendum (2026-07-17): why
> this project was stopped."** A rating system was found to be the wrong tool for
> cubing (not just under-validated): chess needs Elo because form/single-game
> outcomes are genuinely volatile relative to skill; cubing's skill measurement
> (time) is already low-noise and near-deterministic, so a rating solves a
> problem this domain doesn't have. Confirmed empirically via a correlation
> check between rating and official average time (world/continent/country,
> world Spearman ρ = −0.495, strengthening only to ≈−0.83 for the most
> established competitors — most of the population's "rating" was measuring
> participation count, not speed). The checklist below is kept as an accurate
> historical record of what was done (Phases 0–1 complete, functioning code);
> Phase 2+ were never started and should not be, absent a direct rebuttal of
> the addendum.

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

- [x] `analysis/pipeline.py`: load `results`, `competitions`, `round_types` from
      `data/` (TSV; `persons` joined separately for display, e.g. in a notebook —
      not needed by the pipeline itself), sort rounds chronologically per event
      (competition start date, then WCA's own `round_types.rank` within a
      competition — no per-round date exists), replay round-by-round through
      `PlackettLuce`, tracking each competitor's (mu, sigma) over time. Run via
      `python analysis/pipeline.py --event 333`. Done 2026-07-17; smoke-tested on
      3x3 (281,019 rated competitors, ~52s) — resulting top-of-leaderboard order
      (Kolasiński, Park, S. Weyer, P. Weyer, Garrett, Zemdegs, Ponce, ...) already
      passes an eyeball sanity check against known elite competitors, ahead of the
      real Phase 2 validation below.
  - **Known limitation, noted not fixed**: WCA's export has no head-to-head
      bracket/pairing data for `format_id == 'h'` (Head-to-Head) rounds, only
      final `pos` — so those rounds are replayed like any other free-for-all
      round on `pos` alone, which isn't quite the same signal as a real bracket
      result. Rare (166 / ~6.7M result rows as of the 2026-07-15 export, all in
      2026 competitions) and left as an accepted gap; documented in
      `pipeline.py`'s module docstring rather than special-cased.
  - **Single-entrant rounds** (discovered while running, not anticipated up
      front): a round with only one competitor (rest DNS/no-show) has nothing to
      compare against — Plackett-Luce needs >=2 teams — so `replay_event` skips
      those rounds.
- [x] Encode these design points with a placeholder/default choice, each flagged for
      the analysis phase to confirm or revise (same iterate-from-real-data process as
      the sibling project's `report.md`):
  - **Tie handling** — pass `pos` straight through as OpenSkill's rank list
      (equal `pos` = tie) as a starting default; decided in-chat 2026-07-15 to
      validate this via analysis rather than reasoning it out upfront. Implemented
      as-is; verified ties resolve sensibly in a standalone 3-competitor check.
  - **Cold start prior** — CLAUDE.md already decided *what kind* of prior
      (global per-event population prior, not field-specific, not cross-event); the
      actual numeric mu0/sigma0 per event still need deriving from data (Phase 2).
      Use library defaults as placeholder until then. Implemented via bare
      `model.rating()` (library default mu=25, sigma=25/3) for any unseen
      `person_id`.
  - **Tunable knobs** (`beta`, `tau`, `limit_sigma`) — start with library defaults,
      only touch if Phase 2 validation shows a clear problem. Implemented: no
      overrides passed to `PlackettLuce()`.
- [x] Output: a per-competitor, per-event (mu, sigma) history (or at least final
      snapshot) that the analysis notebooks can consume. Implemented as a final
      snapshot only (not full history) — `person_id, event_id, mu, sigma, ordinal,
      n_rounds`, written to `analysis/output/<event>_ratings.csv` (gitignored,
      regenerable). Full per-round history deferred until a notebook actually
      needs it.
- [x] `analysis/report.py`: quick human-friendly viewer for the CSV above, ahead of
      the real Phase 2 validation — self-contained, searchable/sortable/filterable
      HTML (joins in names/country from `persons.tsv`; WR/Single/Average from
      `ranks_average.tsv`/`ranks_single.tsv`; continent from
      `countries.tsv`/`continents.tsv`), no server needed. Columns: Rank, WCA ID,
      Name, Country, Rating (ordinal), WR (WCA's own official world rank by
      average), Single, Average, Rounds — mu/sigma dropped from the display for
      now. Continent/Country dropdowns (dependent — picking a continent narrows
      the country list) filter alongside the existing name/WCA-ID search.
      `python analysis/report.py --event 333` reads
      `analysis/output/333_ratings.csv` and writes `333_ratings.html` next to it
      (also gitignored — regenerate, don't commit; ~24MB for 3x3's 281k
      competitors, embeds the full dataset as JSON so search/filter covers
      everyone, not just a top-N slice).
  - **Bug found and fixed while wiring in WR/Single/Average**: building row
      arrays via `merged[cols].values.tolist()` silently upcasts a whole mixed
      dtype row into one homogeneous ndarray, turning the `None` placeholders
      (for competitors with no valid average, e.g. `2014KASH04`) back into
      float `NaN` — which `json.dumps` then emits as a bare `NaN` token,
      invalid JSON that throws in `JSON.parse()`. Confirmed this actually broke
      the page (not just theoretical) before fixing it by building each
      column's values independently via `_nullable_int_list` instead of one
      shared array. Worth remembering for any future column added the same
      way.
- [x] Cold-start mu re-anchored from OpenSkill's library default (25) to 1500
      (`pipeline.DEFAULT_START_MU`, overridable via `--start-mu` on both
      `pipeline.py` and `report.py`) — user request 2026-07-17, "so I can see
      what it shows" against a more chess-Elo-familiar scale. 1500 chosen as
      the generic Elo-family convention (e.g. Lichess's population mean);
      chess itself has no single universal starting number. Verified
      empirically (not just assumed) that this is a pure display re-anchor:
      Plackett-Luce's update is translation-invariant in mu holding
      sigma/beta/tau fixed, so every competitor's mu/ordinal at every point
      in the replay shifts by exactly the same constant (+1475) — confirmed
      both via a 3-competitor isolated test and against the full 3x3 replay
      (Kolasiński: 298.44 &rarr; 1773.44). No change to relative ratings,
      spread, or convergence.
- [x] `report.py`'s WR column made scope-dynamic per user request
      2026-07-17: shows **WR** (world rank) with no filter, **CR** (continent
      rank) once a continent is picked, **NR** (country/national rank) once a
      country is picked — all three pulled from `ranks_average.tsv`'s
      `world_rank`/`continent_rank`/`country_rank` columns (WCA's own
      official ranks by average; only `world_rank` was being used before).
      Header label and sort both follow the active scope.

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
