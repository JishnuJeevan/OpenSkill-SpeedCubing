# Speedcubing Rating System — Discussion Overview

## Problem
Speedcubing (WCA competitions) has no standard skill-rating system today — WCA rankings just sort by Ao5/single time, with no Elo-like number, no cross-cuber probability estimate, and no confidence/consistency tracking.

## Core models discussed

### Plackett-Luce (PL)
- Generalizes Bradley-Terry (pairwise) to full rankings of any length.
- Each competitor has a latent **strength** parameter θ. Given strengths, PL predicts the probability of an entire ranking (or any slice of it: who wins, who podiums, head-to-head).
- Sequential structure: P(1st) ∝ strength / sum of all strengths; remove that competitor; P(2nd) ∝ strength / sum of remaining; etc.
- Strength is only meaningful *relative* to other competitors (scale-free) — not a human-readable rating on its own.
- Fitting historically done via MLE / the MM (minorization-maximization) algorithm — standard, efficient, no heuristic search needed.
- Converting strength to a familiar rating: `rating = 1500 + 400 × ln(θ) / ln(10)` (Elo-style rescaling of log-strength). This is equivalent to Bradley-Terry once you take logs.

### Why not just use inverse of Ao5 time as "strength"?
- Would work as a quick seed, but:
  - Bakes in an arbitrary nonlinearity (a 1s gap matters very differently at elite vs. slower times, with no data-driven justification).
  - No memory of consistency — every round would be recomputed from scratch off the latest average.
  - No concept of "beating expectations" — raw time never updates based on round results, only on new solves.
  - No uncertainty/confidence tracking (5 solves vs. 500 solves look identical).
  - Effectively just re-ranks the same times WCA already publishes — doesn't add anything new.

### Elo
- Built for 2-player pairwise games. Rating gap → expected win probability via logistic curve:
  `P(A beats B) = 1 / (1 + 10^((rating_B - rating_A)/400))`
- Update: `new_rating = old_rating + K × (actual_result − expected_result)`
- Natively pairwise — needs adaptation for N-way rounds (5 cubers racing at once).

### Glicko / Glicko-2
- Adds **rating deviation (RD)** — a confidence interval per competitor. High RD (new/inactive competitors) → ratings move more per event; low RD (established, active competitors) → ratings move less.
- RD widens automatically during inactivity.
- Glicko-2 adds **volatility** — detects streaky/inconsistent performers vs. steady ones, and adjusts reactivity accordingly. Very relevant for cubing (some cubers are consistent, others streaky).

### Why PL + Elo/Glicko together (≈ TrueSkill)
- Elo/Glicko define *how to update* a rating from surprise, but don't define what "expected" means for a 5-way round — that's PL's job.
- **PL** → computes expected score for a multi-cuber round using current ratings.
- **Elo-style update** → compares expected vs. actual score, adjusts ratings.
- **Glicko-style RD** → tracks per-cuber confidence, controls how much each round should move a rating.
- This combination is essentially what **TrueSkill** already implements — worth considering as an off-the-shelf base rather than hand-rolling from scratch.

## The core mechanics (worked through with 5 cubers)

### Computing expected score (no inverse time involved)
1. Convert rating to PL strength: `θ_i = 10^(rating_i / 400)`
2. Pairwise win probability: `P(i beats j) = θ_i / (θ_i + θ_j)`
3. Expected score for competitor i = sum of P(i beats j) over all opponents j in that round.
- Times are **never** used to compute the expected side — only ratings are. Times are only used to determine the *actual* rank/score after the round happens.

### Computing actual score
- Based on final round rank: 1st place "beats" all others below them (contributes 1 point per opponent beaten), 2nd beats everyone below them, etc.

### Update rule
`new_rating_i = old_rating_i + K × (actual_score_i − expected_score_i)`

## Cold start (first-ever competition / first-ever appearance of a cuber)
- Everyone starts at the same rating (e.g., 1500) with high uncertainty (RD).
- Since ratings are equal, θ's are equal, every pairwise P = 0.5, so expected score is identical for everyone (e.g., 2.0 out of 4 in a 5-person round) — no need for inverse time or any seeding.
- The first round's *actual* results (from real times) then produce the first real rating spread via the update rule.
- New cubers joining later in history get inserted at 1500/high-RD the moment they first appear, then evolve normally from there.

## Applying this to real WCA historical data (2003 → 2026)
1. **Data source**: WCA publishes an official public export (competitions, results, persons) — no scraping needed.
2. **Chronological sort**: order every round, across every competition, by date — from the first WCA competition (2003) forward.
3. **Sequential replay**: for each round in time order — pull each competitor's *current* rating → compute expected score via PL → compare to actual round result → update ratings → move to next round.
4. **New competitors**: inserted at default rating/high RD the first time they appear in the data.
5. **Per-event ratings — decided**: ratings are calculated **separately per event** (3x3, OH, 4x4, Pyraminx, etc.), not one combined overall rating, since skills don't transfer uniformly across events. This means ~20 independent replay passes, one per event (parallelizable, since events don't depend on each other).

## Computational feasibility
- ~20,000+ competitions since 2003, with millions of individual results across all events combined.
- The rating math itself is cheap: a handful of arithmetic operations per round (no iterative optimization/convergence loop) — a single sequential pass through history, likely seconds to low minutes per event on ordinary hardware.
- The real engineering cost is in data handling, not the model:
  - Parsing/joining the WCA relational export
  - Chronological sorting across hundreds of thousands of rows
  - Fast per-(cuber, event) rating lookups (e.g., hash map, O(1) access) during replay
  - Handling person ID merges/duplicates in the WCA data
- Once built, this is a one-time historical replay; going forward, new competitions can be processed incrementally (append-only) rather than recomputed from scratch.

## Open / not-yet-decided
- K-factor / uncertainty decay scheme: fixed K for everyone vs. Glicko-style K that shrinks as a cuber accumulates more rounds (so veterans move less per event than newcomers). **Not yet decided.**

## Note
This project (speedcubing rating system) is intentionally kept separate from the swarm intelligence / Rubik's-cube-solving research project — no swarm optimizers involved here.
