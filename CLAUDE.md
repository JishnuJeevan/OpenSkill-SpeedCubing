# CLAUDE.md

This file provides guidance to Claude Code when working in this repository.

> **PROJECT CONCLUDED 2026-07-17.** This project was stopped, not paused — see
> "Addendum (2026-07-17): why this project was stopped" at the end of this file
> before doing any further work here. The rest of this file is kept as historical
> record of the reasoning that led to building it, which the addendum then
> overturns. Do not resume Phase 2 or build the website without directly
> addressing the addendum's argument first.

## Project Overview

This is a **greenfield implementation project**: a public, continuously-updating,
cross-competitor **skill rating** for WCA (World Cube Association) competitors, built
on **OpenSkill** — a Plackett-Luce-based Bayesian rating model (mu/sigma per
competitor, in the TrueSkill/Glicko family) fit purely from **finishing position**
within each round, deliberately **not** from raw solve times.

Background reading: `docs/speedcubing-rating-system-overview.md` — an earlier
discussion of Plackett-Luce/Elo/Glicko/TrueSkill mechanics (5-competitor worked
examples, for pedagogical clarity — the field-size question below supersedes the
library choice implied there).

## Relationship to the sibling project (`WCA-Rating-System-Design`)

This is an **intentionally separate project**, not a replacement or a phase of the
sibling repo. That project:
- Computes **Career Rating** (lifetime cumulative) and **Performance Rating**
  (per-competition, no aggregation) from an inverse-time Base Score formula.
- Explicitly does **not** build a leaderboard, ranking, or "who's best right now"
  feature of any kind — every accumulation-based attempt at that was found
  structurally biased (rewards longevity/volume, or is exploitable by competing
  less), and a chess-Elo-style relative-comparison rating was considered and
  rejected too, on the grounds that it throws away cubing's objective time
  measurement for no benefit (see that repo's `analysis/report.md` §7 addendum).
- Deferred the "who's best right now" question to a future **Phase 3**: integrating
  with an existing time-distribution simulation tool (`wca-odds-next`), not building
  a rating formula.

**This project is the alternative path that sibling project deliberately chose not to
take**: instead of simulating time distributions, it answers "who's best right now"
via a rank-only Bayesian rating, accepting the tradeoff of discarding time data in
exchange for a familiar, established rating shape (mu/sigma per competitor, updated
incrementally, converges/stabilizes for established competitors — same qualitative
behavior as chess Elo) that's easier for end users to recognize and trust than a
made-up formula.

## Core Design Decisions

### Why build a rating system at all, when cubing has objective times
Unlike chess — which has no objective skill measure and needs Elo purely to
manufacture one — cubing already has an objective measure (solve time). This raises
the fair question of whether a rating system adds anything at all. It does, because
a rating and a time answer two different questions:

- **A time answers "how fast are you."** WCA's own Persons/Rankings pages already
  answer this via best single/average — no new system needed there.
- **A time cannot, by itself, answer "have you beaten this specific person."** Two
  times from different competitions, different scrambles, different days (sometimes
  years apart) aren't a head-to-head result — there's no direct comparison to read
  off. The only way to know who's better *right now*, across the whole competitor
  pool, is through the chain of shared competitive results — wins and losses
  propagated transitively across everyone who has ever competed together. That
  transitive comparison is exactly what a Plackett-Luce rating computes and a raw
  time cannot.

**Corollary — rating tracks demonstrated results, not latent ability.** Because
rating only moves via actual head-to-head outcomes, a competitor's rating can only
exceed a rival's once they've actually placed above that rival in a shared round.
Getting objectively faster in practice (e.g. dropping a solve time from 12s to 9s)
does nothing to a rating until it's cashed in against a higher-rated competitor in
an actual round — and even then, no particular time is required, only placing
ahead on the day. This is a restatement, from the ratings side, of the field-access
limitation below: rating is gated by *proven* wins over stronger competitors, not by
raw ability that never gets the chance to face them.

### Why rank-only (no time value used)
A competitor who averages 4 seconds will beat one who averages 10 seconds in
essentially every round they share (barring a bad DNF/pop). Win/loss and finishing
position already encode speed transitively through results — you don't need the raw
time value to recover a speed-correlated rating. This also sidesteps the sibling
project's cross-event unit-conversion problem entirely: a rating is just a number,
not a time, so events with wildly different scales (FMC moves, 3x3 centiseconds,
333mbf's encoded score) don't need any per-event display-scale handling.

**Known, accepted limitation**: like any purely relative-comparison (win/loss-based)
rating, a genuinely fast competitor whose only access is to weak fields can't fully
prove their ability — beating weak opponents nets little rating gain regardless of
how fast the times actually were. Rating gets capped by the strength of competition
faced, not just by ability. This is the exact "field-access bias" the sibling project
also ran into with every accumulation-based Live Rating candidate; it's a structural
property of any system that only uses relative outcomes rather than absolute times.
Accepted as a known tradeoff of choosing "established and rank-based" over
"time-based and made-up" — not something to try to patch with a heuristic later.

### OpenSkill, not TrueSkill
- **TrueSkill (Microsoft) is patented** — fine for research, a problem for a public
  website. Ruled out on that basis alone.
- **OpenSkill** (Weng-Lin Bayesian approximation) is MIT-licensed, Plackett-Luce
  based, and uses closed-form updates instead of TrueSkill's factor-graph
  message-passing — deliberately built as a patent-unencumbered alternative with
  equivalent accuracy.
- **Library**: Python package `openskill` (`pip install openskill`,
  github.com/vivekjoshy/openskill.py, docs at openskill.me, MIT license, actively
  maintained — v6.2.0 as of this writing). Use the `PlackettLuce` model class from
  `openskill.models` — it's the model built for exactly this shape of input (a full
  ranking of N competitors per round, not just pairwise). Each competitor is a
  `Rating` object with `.mu`/`.sigma`; call the model's `.rate()` method with a list
  of teams-of-one (each competitor as a 1-person "team") ordered by round finish
  position (ties get the same rank index) to get updated ratings back. No need to
  hand-derive the update math.
- **Field size**: WCA rounds can have hundreds of competitors (large first rounds at
  major opens/championships). Plackett-Luce's sequential factorization makes
  likelihood computation O(N) per round regardless of library — not a concern either
  way. The real difference is TrueSkill's message-passing inference, designed for
  small multiplayer lobbies (2-16 players), getting numerically heavier at large N;
  OpenSkill's closed-form approach avoids this and is used in production for
  large free-for-all rankings (100-player battle-royale-style esports ranking is the
  standard real-world precedent) — the right tool for WCA's field sizes.

### Per-event ratings
Separate OpenSkill rating per WCA event (3x3, OH, 4x4, Pyraminx, FMC, etc.), not one
combined rating — skills don't transfer uniformly across events. Same principle as
the sibling project's per-event Career/Performance Rating.

### DNF / pop handling
Use WCA's own official `pos` (result position) column directly as the actual-rank
input — WCA's own ranking already places DNF below every valid result in a round, and
ties are already broken by `best` single per WCA's official rules. No custom
Base-Score-style DNF decision is needed here (unlike the sibling project, which had
to decide `zero` vs `exclude` because it computes its own Base Score from time —
irrelevant here since this project never computes a Base Score at all).

### Chronological replay (required, unlike the sibling project)
OpenSkill ratings are **path-dependent** — today's rating depends on the sequence of
every prior round. This is different from the sibling project's Round Score, which is
self-contained per round (no history needed). This project therefore requires a full
chronological replay, per event, from the earliest available WCA competition for that
event forward — process every round in date order, pull each competitor's current
(mu, sigma), compute the round update, move to the next round.

### Cold start
New competitors are seeded with a **global population prior** for that event (mu,
sigma derived from the overall population distribution) — not a prior based on the
specific competition's registered field (would reintroduce field-access bias into the
prior itself) and not derived cross-event (skill doesn't reliably transfer between
dissimilar events). Decision inherited from prior brainstorming in the sibling
project (`.claude/memory/project_phase3_prediction.md`, 2026-07-12 entry) — this
project is effectively that brainstormed design, actually implemented.

## Data

The WCA public export (competitions, results, persons, events) from
https://www.worldcubeassociation.org/export/results — see `data/README.md` for the
specific tables/columns needed. **Decided 2026-07-15: the user downloads this
independently** rather than copying/symlinking from the sibling repo, since this
folder is being moved to stand alone. `result_attempts.tsv` (individual solve times)
is **not** needed — this project rates on `pos` (finishing rank) only.

## This repo is now standalone

As of 2026-07-15 this folder was moved out of `WCA-Rating-System-Design` and is no
longer a subfolder of that repo — do not assume access to it, its `.claude/memory/`,
or its `CLAUDE.md` in future sessions. Everything needed to pick this project back up
is captured in this file; the "sibling project" references above are historical
context (why this project exists, what it deliberately does differently), not a live
dependency.

## Status / suggested build order (historical — see addendum below)

Scaffolded 2026-07-15. Phase 0 (understand OpenSkill) and Phase 1 (build the
pipeline) from `todo.md` were both completed 2026-07-16/17: `analysis/pipeline.py`
does the full chronological replay (verified against real data — WC1982 through
mid-2026, 14,996 competitions, 42,486 rounds, for 3x3 alone) and
`analysis/report.py` generates a searchable/filterable HTML leaderboard from its
output. Both work correctly. Phase 2 (validation) was then started informally —
a correlation check between the resulting rating and WCA's official average
time — and that check is what produced the finding in the addendum below that
ended the project. See `todo.md` for the full done/not-done detail of Phases 0–1;
it's accurate and worth keeping if this reasoning is ever revisited, since the
pipeline itself isn't wrong, it's just answering a question that turned out not
to be worth asking. Phases 2 (remainder) and 3 (website) were never started.

Suggested order this project followed, mirroring the sibling project's proven
approach (data analysis first, validate before building UI) — kept here as
context for the addendum, not as forward-looking guidance:

1. **Core pipeline module** (`analysis/pipeline.py`): load
   competitions/results/persons/events, sort chronologically, and implement the
   per-event replay loop described above using `openskill`'s `PlackettLuce` model.
2. **Validation**: run the replay for one event (3x3 — largest dataset, most
   name-recognizable competitors) and compare the resulting rating order against
   WCA's own official ranking, the same ground-truth approach the sibling project
   used throughout its analysis. This is the step that surfaced the addendum's
   finding.
3. **Cold-start / population-prior notebook**: never reached.
4. Repeat the replay for remaining events: never reached.
5. Website: never reached.

## Addendum (2026-07-17): why this project was stopped

**Verdict: rating is the wrong tool for cubing, not just an under-validated one.**
This isn't a Phase 2 tuning problem (bad prior, wrong tie handling, needs more
data) — it's a category error in the original premise, caught by re-examining
the "why build a rating system at all" argument in Core Design Decisions above
against what a rating system is actually *for*.

### The argument that held up until now
That section's justification was: a raw time can't answer "have you beaten this
specific person," only a chain of transitive head-to-head results can, so a
Plackett-Luce rating adds something time alone can't. True in a narrow technical
sense. Turned out to be practically irrelevant.

### Why chess needs Elo and cubing doesn't
Elo-family ratings (Elo itself, Glicko, TrueSkill, OpenSkill) exist to solve one
specific problem: extracting a stable skill estimate from *noisy, discrete*
outcomes, in a domain with no direct measurement of skill. Chess is exactly that
domain — a single game's result is only loosely coupled to underlying skill:
preparation, nerves, a single tactical blunder, or a bad matchup style can flip a
result regardless of the rating gap, and *form itself is volatile* — a player's
true strength can swing hard over months. The concrete example that clarified
this: Magnus Carlsen-successor-tier player Gukesh D peaked at world rank 3, then
dropped to rank 26 (plausibly stress/burnout after winning the World
Championship), and is now being challenged by a rank-4 player; earlier, as a
rank-13 player entering the Candidates, Gukesh beat rank-2 (Caruana) and rank-3
(Nakamura) on his way to winning it. That kind of result — a meaningfully
lower-rated player beating multiple higher-rated players in the same event — is
unremarkable in chess. Elo/TrueSkill/OpenSkill's whole design is built to model
exactly that uncertainty.

Cubing doesn't have that uncertainty to model. An average-of-5 is a low-noise,
near-deterministic measurement: given two competitors' real average times, you
already know who wins essentially every round they share, barring a rare
DNF/pop. There is no cubing equivalent of a rank-13 player beating rank-2 and
rank-3 in the same event absent a mistake — and mistakes are the rare exception,
not, as in chess, close to the median outcome between closely-matched players.
Nor does cubing skill exhibit chess-style *form volatility*: it's a motor skill,
not a psychological/preparation-dependent one, and it's sticky — a competitor
who takes years off typically needs only days of practice to return near their
old level (regression is rare; being *overtaken* by others who kept training is
the normal failure mode, not your own rating collapsing the way Gukesh's did).
A system built to model volatility that doesn't exist there is solving a problem
cubing doesn't have, while discarding the one high-fidelity signal (time) it
does have.

### The access asymmetry makes it worse, not just redundant
Even setting the volatility argument aside, the field-access bias this project's
Core Design Decisions already flagged as a known, accepted limitation turns out
to be structurally worse here than in chess. Modern chess rating (Lichess/chess.com)
mostly solved geographic/access barriers with instant online matchmaking against
the whole world; a WCA rating can only move via physical, costly, travel-gated
competitions, which most competitors have limited access to. There's no
equivalent fix available for cubing short of the sport itself changing.

### Empirical confirmation, not just theory
A quick correlation check (2026-07-17, `analysis/pipeline.py --event 333` with
`start_mu=1500`, joined against `ranks_average.tsv`'s official average time,
n=275,066 rated competitors with a valid average) backs this up directly:

| Scope | n | Pearson r | Spearman ρ |
|---|---|---|---|
| World | 275,066 | −0.219 | −0.495 |
| Africa | 4,547 | −0.274 | −0.516 |
| Asia | 86,591 | −0.209 | −0.511 |
| Europe | 66,109 | −0.225 | −0.428 |
| North America | 75,817 | −0.232 | −0.523 |
| Oceania | 13,540 | −0.247 | −0.510 |
| South America | 28,462 | −0.248 | −0.486 |
| USA | 58,402 | −0.226 | −0.505 |
| China | 27,062 | −0.196 | −0.494 |
| India | 18,778 | −0.235 | −0.550 |
| Poland | 6,375 | −0.217 | −0.385 |
| Australia | 11,443 | −0.247 | −0.525 |

Only moderate everywhere — and the moderate part turns out to be explainable.
Filtering by rounds played (a proxy for how much competitive access a person has
had) shows why:

| Min rounds played | n | Pearson r | Spearman ρ |
|---|---|---|---|
| ≥1 (everyone) | 275,066 | −0.219 | −0.495 |
| ≥5 | 67,864 | −0.421 | −0.781 |
| ≥10 | 35,535 | −0.492 | −0.824 |
| ≥20 | 17,578 | −0.561 | −0.827 |
| ≥50 | 6,024 | −0.661 | −0.837 |

Correlation strengthens sharply and monotonically with rounds played, plateauing
around ρ ≈ −0.83 — never reaching nearer 1.0 even for the most established
competitors. That residual gap is explainable by DNFs/pops and by rounds-played
still being a limited, access-gated sample, not by genuine week-to-week skill
volatility of the kind Elo is built to track. The weak world-level number is
this project's own Phase 2 checklist item ("does the field-access limitation
show up concretely in the real data... confirm rather than assume") answered:
yes, concretely, and severely enough — most of the rated population's "rating"
is measuring participation count, not speed — to undermine the project, not
just flag a caveat for it.

### Conclusion
Given cubing already has an objective, low-noise, directly comparable skill
measurement (time) that predicts competitive outcomes reliably on its own, and
given cubing skill doesn't exhibit the kind of volatility a rating system is
built to model, a Plackett-Luce/Elo-family rating is the wrong tool for this
domain — not an under-tuned instance of the right one. This matches the sibling
project's original call to reject a chess-Elo-style rating (see "Relationship to
the sibling project" above) — this project was built to double-check that
rejection, and the data confirms it was correct.

**If this idea is ever proposed again** (by a future session, a future
collaborator, anyone), it needs to engage with this addendum directly — what,
specifically, is different about the new proposal that avoids the volatility
argument and the access-asymmetry argument above — not just re-attempt the same
approach hoping for a different validation outcome. Absent that, the answer is
no.

**What's still here, for reference**: `analysis/pipeline.py` (chronological
Plackett-Luce replay, works correctly) and `analysis/report.py` (searchable HTML
leaderboard generator, works correctly) are functionally sound tools — they were
just answering a question, in this domain, that wasn't worth answering. No
further work is planned on either.
