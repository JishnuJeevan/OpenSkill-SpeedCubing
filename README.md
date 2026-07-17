# OpenSkill SpeedCubing

A public, continuously-updating, cross-competitor **skill rating** for WCA (World
Cube Association) competitors, built on **OpenSkill** — a Plackett-Luce-based
Bayesian rating model (mu/sigma per competitor, in the TrueSkill/Glicko family) fit
purely from **finishing position** within each round, deliberately not from raw
solve times.

Full design rationale, decisions, and status live in [`CLAUDE.md`](CLAUDE.md) —
start there. Key points:

- **Why a rating on top of objective times**: a time answers "how fast are you,"
  but only a rating (chained head-to-head results across the whole competitor pool)
  can answer "have you beaten this specific person, right now."
- **Rank-only**: uses each round's official `pos` finishing order, not solve times —
  sidesteps cross-event unit conversion (FMC moves, 3x3 centiseconds, 333mbf score,
  etc.) since a rating is just a number.
- **Per-event ratings**: separate rating per WCA event; skills don't transfer
  uniformly across events.
- **OpenSkill over TrueSkill**: MIT-licensed and patent-unencumbered, closed-form
  updates suited to WCA's large round sizes.
- **Chronological replay**: ratings are path-dependent, so the pipeline replays
  every round in date order per event, from the earliest available competition
  forward.

This project is an intentionally separate, alternative path from a sibling project
(`WCA-Rating-System-Design`), which computes lifetime/per-competition scores from
solve times and explicitly does not build a leaderboard. See `CLAUDE.md` for the
full comparison.

## Status

Greenfield — scaffolded, no pipeline code yet. See [`todo.md`](todo.md) for the
phased build plan (Phase 0, understanding OpenSkill, is complete) and
`.claude/MEMORY.md` for this project's local memory index.

## Layout

- `analysis/` — pipeline code and validation notebooks (Phase 1+, not yet written).
- `data/` — WCA public data export; see [`data/README.md`](data/README.md) for what
  to download and which columns are used. Not checked into git.
- `docs/` — background reading, including
  [`speedcubing-rating-system-overview.md`](docs/speedcubing-rating-system-overview.md).
- `.venv/` — local Python virtualenv (not conda); `openskill` is installed.

## Setup

```bash
source .venv/bin/activate
pip install -r requirements.txt  # if/when one exists — currently just `openskill`
```

Download the WCA public export per `data/README.md` before running any pipeline
code.
