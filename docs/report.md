# WCA Performance Rating System — Analysis Report

Paper-ready write-up of findings from each analysis notebook in `analysis/`. See the
corresponding notebook for the full code and raw output; this document holds the
prose conclusions.

## 1. DNF Handling (`01_dnf_handling.ipynb`)

### Base Score input correction

Before comparing DNF handling strategies, a data-modeling issue in the Base Score
input had to be corrected. The rating system's original rule computed Base Score
from `average`, falling back to `best` only when `average = 0` (intended to cover
Best-of-1/2/3 finals, where the WCA database does not record an average). This rule
holds for standard events — in 3x3x3, Best-of-3 rounds have `average = 0` in 100% of
recorded results. It does not hold for blindfolded events: in 3x3x3 Blindfolded,
Best-of-3 rounds populate `average` with a mean-of-3 value in 98% of results, even
though WCA regulations rank these rounds by best single, not by that mean. As a
result, a competitor who solved 1 of 3 attempts (a real, ranked result reflected in
`best`) but failed the other two would have `average = -1` (a mean-of-3 requires all
three attempts to succeed), and the original rule would misclassify them as a full
DNF. This was not a rare edge case: it affected 55.8% of all 3x3x3 Blindfolded
results ever recorded, 44.0% of 4x4x4 Blindfolded, and 33.7% of 5x5x5 Blindfolded.

The fix: for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`), Base Score is now
always computed from `best`, regardless of format, matching how WCA actually ranks
these rounds. This corrected the measured 3x3x3 Blindfolded DNF rate from a spurious
~90% (an artifact of the misclassification) to a realistic 34.5%.

### DNF rate by event

With the corrected Base Score input, DNF rates were measured across the four BLD
events and 3x3x3 Cube as a non-BLD baseline:

| Event | DNF rate |
|---|---|
| 3x3x3 Blindfolded | 34.5% |
| 4x4x4 Blindfolded | 50.1% |
| 5x5x5 Blindfolded | 63.0% |
| 3x3x3 Multi-Blind | 36.6% |
| 3x3x3 Cube (baseline) | 0.8% |

BLD events DNF 50–90x more often than a standard event. This confirms the premise
motivating this analysis: a DNF in a BLD event is a structurally different outcome
than a DNF in a standard event, where it overwhelmingly reflects an execution
mistake rather than a difficult, high-variance attempt.

### Round Score distribution under each DNF mode

Two DNF handling strategies were compared:

- **`zero`**: a DNF competitor receives Base Score 0 but remains in the round's
  scoring pool, so every finisher counts them as "beaten." Because their own Base
  Score is 0, this does not benefit finishers, but the DNF competitor's own Round
  Score becomes `0 + (small sum of anyone ranked below them) − (sum of everyone who
  finished ahead)` — a substantial negative number in a competitive field.
- **`exclude`**: a DNF competitor is removed from the round's scoring pool entirely.
  They are not counted as "beaten" by anyone and do not count anyone as "ahead" of
  them. Their Round Score is a neutral 0.

Under `exclude`, every DNF result produces Round Score exactly 0 by construction.
Under `zero`, DNF Round Scores spread substantially negative — for 3x3x3
Blindfolded, the 1st percentile of DNF Round Scores is approximately −0.014, roughly
equivalent to the combined Base Score of beating twenty sub-20-second finishers in a
single round. Given DNF occurs in over a third of all 3x3x3 Blindfolded results, this
is not a rare tail penalty but a routine one under `zero` mode.

### Impact on top-10 world-ranked competitors

The decisive test was whether `zero` mode produces sensible ratings for elite BLD
competitors. The effect varies sharply by event:

- **3x3x3 Blindfolded**: top-10 world-ranked competitors DNF rarely (0–13% of
  rounds), reflecting high execution accuracy at the elite level. `zero` mode costs
  them only ~3.4% of career rating on average relative to `exclude` — the two modes
  are nearly interchangeable for this group.
- **4x4x4 / 5x5x5 Blindfolded**: even top-10 world-ranked competitors DNF 5–36% of
  rounds, since these events are intrinsically harder regardless of skill. `zero`
  mode costs this group ~30% of career rating on average, and for two competitors —
  a #9-ranked 4x4x4 Blindfolded competitor and a #8-ranked 5x5x5 Blindfolded
  competitor — `zero` mode pushes their entire career rating **negative**, i.e. a
  top-10-in-the-world competitor scoring worse than someone who has never attempted
  the event.

### Decision

`dnf_mode = "exclude"` for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`);
`dnf_mode = "zero"` for all other events. This is now the default behavior of
`pipeline.py`'s `compute_round_scores` via `default_dnf_mode(event_id)`
(`dnf_mode="auto"`). The `zero` mode's effect on 4x4x4/5x5x5 Blindfolded — pushing
elite competitors' career ratings negative — is clear evidence that punishing DNF is
unfair in events where even the best competitors in the world fail regularly. For
non-BLD events, DNF is rare (well under 1%) and typically reflects a genuine
mistake, so `zero` mode's punishment is both appropriate and low-risk of this kind of
distortion. Both modes remain available as an explicit override in `pipeline.py` for
further testing.

## 2. Competition Strength Check (`02_competition_strength.ipynb`)

Competition Rating is the unit of accumulation for both Career Rating (cumulative
sum) and Performance Score (weighted average of the last N). If a Competition
Rating from Worlds doesn't outweigh one from a small local, both ratings are broken
at the source, so this is the load-bearing assumption checked before analyzing N,
half-life, or the rating distribution.

### Main test: the same competitor at Worlds vs. a small local win

Using 3x3x3, every competitor who both won (`pos == 1` in the Final) a small
competition (field size ≤ 20) and separately appears in a World Championship's
results was identified via `WCA_export_championships.tsv`
(`championship_type == 'world'`). 466 competitors satisfy both conditions; the
strongest-ranked is **Max Park** (world rank #13, multiple-time world champion),
who won `RenoFall2018` — a 20-person Northern California local — and has attended
every World Championship from 2013 to 2025.

| Competition | Field size | Competition Rating |
|---|---|---|
| RenoFall2018 (won, local) | 20 | 0.0316 |
| WC2019 (Worlds) | 807 | 1.052 |
| WC2025 (Worlds) | 1823 | 2.391 |

For the same competitor at a comparable skill level, WC2019 scores **33x** higher
than the small local win, and WC2025 (the largest Worlds yet) scores **76x**
higher. Plotting Competition Rating against field size across Max Park's entire
3x3x3 history shows Worlds appearances sitting far above the bulk of local/national
competitions, tracking field size closely throughout. The main test passes: the
rating scale behaves correctly at the extremes.

### Bonus test: a real invite-only comp vs. a large open Nationals

Two real competitions were compared directly, rather than a constructed field:
**CubingUSA All Stars 2025** — an invite-only competition, 81 competitors across
all 17 events (32 in 3x3x3) — vs. **CubingUSA Nationals 2023** — a large open
competition, ~1000 competitors across all events (1014 in 3x3x3). Max Park won
both outright, making him a clean same-competitor, same-era natural experiment.
All Stars' field was genuinely elite — round 1 top 8 in 3x3x3 ran 5.03s–6.37s.

| Competition | Field size (3x3x3) | Max Park's Competition Rating |
|---|---|---|
| CubingUSA All Stars 2025 (invite-only) | 32 | 0.0791 |
| CubingUSA Nationals 2023 (open) | 1014 | 1.3090 |

Nationals scores **16.6x higher**, despite All Stars being the faster, more
elite field and Max Park winning both. This is a direct consequence of what a
winner's Round Score reduces to: for the 1st-place finisher, `sum_ahead` is zero
and `sum_beaten` covers everyone else in the pool, so their Round Score equals the
sum of every Base Score in the round, including their own. That sum grows with the
**number** of competitors far more than with how fast any one of them is — 1014
competitors, even at ordinary open-competition speeds, produce a much larger sum
than 32 competitors at elite speeds. This matches the "competition size naturally
affects rating" design decision already documented in `CLAUDE.md` — the same
mechanism that makes Worlds so thoroughly outscore any local in the main test
above.

### Decision

No formula change — both tests produced the expected, documented behavior. The
main test confirms Competition Rating scales correctly with competition strength
at the extremes. The bonus test confirms and quantifies that field **size**
dominates field **speed**, which is intentional per `CLAUDE.md`'s design
decisions, but is worth surfacing explicitly on the website (e.g. showing field
size alongside Competition Rating) so a small elite field isn't misread as "weak"
relative to a larger, slower one.

## 3. Rating Farming Check (`03_rating_farming.ipynb`)

Career Rating is a cumulative running total (it can dip after a below-average
competition, but has no upper bound — see `report.md` §6 for where this is confirmed
empirically), so it is inherently biased toward competitors who compete more often.
This analysis checks whether that bias is
*exploitable* — whether a competition history dominated by many small, weak-field
local competitions can inflate Career Rating unrealistically. Performance Score is
out of scope here: it only looks at the last N competitions with decay weighting, so
old small competitions fall out of its window and cannot affect it the same way.

**Threshold note**: this analysis originally defined "small" as ≤30 competitors. It
was re-run with "small" redefined as ≤50 competitors — the practical minimum
registration cap most local/small WCA competitions actually run at, so ≤50 better
reflects what a genuinely small competition looks like in practice. "Large" stays
≥200 in both passes. The numbers below are from the ≤50 pass; differences from the
original ≤30 pass are called out inline.

### Finding real subjects

Using `WCA_export_ranks_average.tsv` (274,171 ranked 3x3x3 competitors total, so
top-100 is comfortably world-class), the current top 10 turn out to be dominated by
competitors — mostly Chinese — who almost never attend small competitions,
plausibly because the competitions available to them are already large
regional/national events. Broadening to top 100 surfaces **Caio Hideaki Sato**
(Brazil, world rank #39), whose competition history is dominated by small fields —
not by choice, but because South America's competitive scene is structurally
smaller than Asia's or the US's. Even the region's own continental championship,
`SAC2026` (South American Championship), had only 413 competitors in 3x3x3, versus
1000+ at a typical US or Chinese national championship. Sato has attended 134
3x3x3 competitions, **59** of them small fields (≤50 competitors) and only 3 large
ones (≥200) — at the old ≤30 threshold this was 16 small comps, so the wider
threshold roughly quadruples his small-comp count. As a majors-only comparison at a
similar ability level, **Seung Hyuk Nahm** (Korea, world rank #31) has attended 90
competitions, **3** of them small (0 at the old ≤30 threshold) and 28 large ones —
still reflecting Korea/Asia's much larger competitive scene, just not *quite* as
starkly as "zero small competitions ever."

### Career Rating trajectories

Both competitors' Career Rating trajectories climb steadily over their careers, with
no visible jump or change in slope around Sato's small competitions, even though far
more of his history is now marked "small." Despite attending 44 *more* competitions
than Nahm — including 59 small ones Nahm has only 3 of — Sato's final Career Rating
(7.82) ends up substantially **lower** than Nahm's (22.45). These totals are
identical to the ≤30 pass, since Career Rating itself does not depend on the small/
large threshold — only how competitions get bucketed for this analysis does.

### Per-competition contribution

The direct test is how much a small competition is worth compared to a large one,
for the same person:

| Competitor | Small comps (≤50) | Large comps (≥200) | Avg. rating per small comp | Avg. rating per large comp |
|---|---|---|---|---|
| Caio Sato (rank #39) | 59 | 3 | 0.039 | 0.428 |
| Seung Hyuk Nahm (rank #31) | 3 | 28 | 0.041 | 0.548 |

For Sato, a large competition is worth **~11x** as much Career Rating as a small
one (down slightly from ~13x at the ≤30 threshold, since the wider cutoff pulls in
some medium-small competitions worth a bit more than his very smallest ones). His 59
small competitions — 44% of everything he's ever attended — contribute 29.8% of his
final Career Rating (2.33 of 7.82); removing them entirely would cost him about 30%
of his total. This is a much bigger share than the under-10% seen at the ≤30
threshold, simply because 44% of his competitions now count as "small" instead of
12% — the wider, more realistic threshold captures more of what he actually attends,
not a new loophole. Nahm's per-large-competition value (0.548) stays on the same
scale as Sato's (0.428), and his 3 small comps land at almost the identical
per-comp value as Sato's (0.041 vs. 0.039) — confirming the two are measured
consistently and the gap between them reflects the competitive **scene each has
access to**, not attendance volume. Breaking this down by year (unaffected by the
threshold change, since it groups by year rather than size class), Sato's
per-competition rate holds flat around 0.04–0.09 in every year of his career
regardless of whether he attended 5 or 23 competitions that year, and Nahm's stays
consistently 3–6x higher (0.13–0.41) — attendance volume does not itself buy a
higher rate of return.

### Second example: attendance frequency and longevity, not just field size

A related concern is attendance *frequency* rather than field size — does competing
much more often let a newer competitor out-accumulate a competitor with a much longer
career? **Ryan Pilat** (USA, world rank #39, PB average 5.44s, competing since 2016,
15.3 competitions/year) and **Feliks Zemdegs** (Australia, world rank #47, PB average
5.53s, competing since 2009, 9.8 competitions/year) are a clean real pair: Ryan is now
marginally faster and ranked slightly higher, and competes over 50% more often per
year, but has 7 fewer years of tenure.

| Competitor | Career span | Comps/year | Small comps (≤50) | Large comps (≥200) | Career Rating |
|---|---|---|---|---|---|
| Ryan Pilat | 10.0 yrs | 15.3 | 25 | 11 | 21.02 |
| Feliks Zemdegs | 16.9 yrs | 9.8 | 29 | 35 | 28.03 |

Despite competing far more often per year, Ryan's Career Rating is still **33% behind**
Feliks's — an outcome completely unchanged from the ≤30 pass, since Career Rating
doesn't depend on this threshold. What *does* change is the small-comp picture: at
≤30, Feliks looked like the one attending more small comps by a wide margin (7 vs. 1);
at the more realistic ≤50 threshold their small-comp counts are actually close (29 vs.
25). Feliks's 17-year tenure and 3x more large-field competitions (35 vs. 11) are what
drive the gap, not small-competition attendance either way — raw frequency doesn't
track field-size exposure, and neither threshold changes that conclusion.

This pair also gives a real illustration of Career Rating and Performance Score
correctly diverging (`CLAUDE.md`'s "rewards longevity" vs. "rewards recent form"
distinction): their most recent Performance Scores (N=5, half-life=365) overlap —
Ryan's last five readings run 0.108–0.227, Feliks's run 0.146–0.268 — consistent with
their near-identical current PBs and world ranks. Performance Score correctly shows
them as roughly even *right now*, while Career Rating correctly favors Feliks for his
much larger accumulated competitive output. Neither number contradicts the other; they
answer different questions.

### Decision

No formula change. Career Rating's cumulative, unbounded-ceiling design (it can dip
after a bad competition, but never hits an upper cap) is inherently biased
toward competing more, as expected and documented in `CLAUDE.md`, but that bias is
not exploitable in practice: the per-competition reward scales with field strength
strongly enough (consistent with the competition strength check in §2 above) that
a competition history dominated by small fields — whether by choice or by the
limits of a competitor's local scene — cannot meaningfully substitute for attending
stronger competitions over a longer career. This conclusion is robust to the choice
of "small" threshold: re-running with ≤50 competitors (the practical minimum
registration cap most small competitions use, versus the original ≤30) changes the
magnitude of Sato's small-comp contribution (29.8% of his total vs. under 10%
before) but not the direction or the decision — large comps still outweigh small
ones by roughly an order of magnitude per competition either way. This also means
competitors from regions with structurally smaller competitive scenes (e.g. South
America vs. Asia/US) are not unfairly penalized relative to their actual skill:
their Career Rating simply reflects the competitions genuinely available to them.

## 4. N Parameter Test (`04_n_parameter.ipynb`)

Performance Score is a half-life-weighted, normalized average of a competitor's last
N Competition Ratings, where N (5, 10, or 20) is a user-selectable website setting.
`CLAUDE.md` asked whether the top-100 3x3x3 ranking order is stable across N — if so,
default to N=5 for simplicity. Half-life is a separate open parameter (§5); this
analysis fixes `half_life_days=365` throughout as a working placeholder so N is the
only variable under test.

### Setup

Using the same top-100-by-current-world-rank universe as §3 (`WCA_export_ranks_average.tsv`,
event `333`) — 101 competitors after ties at rank 100 — Performance Score was computed
for every competitor as of a single shared snapshot date (2026-06-27, the latest 3x3x3
competition in the dataset), under N=5, N=10, and N=20. Nearly everyone has enough
history for the comparison to be meaningful: all 101 have ≥5 competitions banked, 99
have ≥10, and 88 have ≥20 (median 59 total competitions, minimum 8).

### Rankings are not stable across N

| Comparison | Top-10 overlap | Spearman rank correlation | Mean \|rank shift\| (max) |
|---|---|---|---|
| N=5 vs. N=10 | 6/10 | 0.764 | 14.38 (64) |
| N=5 vs. N=20 | 5/10 | 0.667 | 17.68 (74) |
| N=10 vs. N=20 | 9/10 | 0.887 | 10.50 (38) |

N=10 and N=20 largely agree with each other; N=5 is the clear outlier in every
measure. Only half of the N=5 top 10 survives at N=20.

### N=5 can badly misrank a genuinely elite competitor

**Ben Zhao** (world rank #70) illustrates the failure mode concretely: he ranks
**dead last (101st)** of the top-101 cohort under N=5, but 37th under N=10 and 27th
under N=20. His competition history explains why — his 5 most recent competitions
before the snapshot all scored low (Competition Rating 0.03–0.10), immediately
following several much stronger results further back (1.06 in mid-2024, 2.13 in
mid-2025) that a 5-competition window excludes but a 10- or 20-competition window
still captures. A world-top-100 competitor landing in last place among his peers
purely from an ordinary short cold streak is a real defect of N=5, not the intended
"responsive to recent form" behavior.

### N=10 captures most of the benefit of N=20

Mean absolute rank shift drops from 14.38 (N5→N10) and 17.68 (N5→N20) to just 10.50
(N10→N20) — most of the settling from N=5's instability has already happened by
N=10. Combined with 88 of 101 competitors having at least 20 competitions banked
versus 99 with at least 10, N=20 is achievable for nearly everyone here but buys
little additional stability over N=10 for a meaningfully longer history requirement.

### Decision

Default to **N=10**, not N=5. `CLAUDE.md`'s guidance was to default to N=5 for
simplicity *if* rankings prove stable across N — they do not: 50–60% top-10 overlap
and the Ben Zhao case show N=5 lets an ordinary short slump dominate a rating and
badly misrank a clearly elite competitor. N=10 already resolves most of that
instability (Ben Zhao recovers to a plausible 37th), tracks N=20 closely (Spearman
0.887, the highest of any pair), and requires half as much competition history to
fill its window. All three values remain available as an explicit user-selectable
setting on the website per `CLAUDE.md`; this decision only concerns the initial
default shown to users.

### Addendum: this decision has since been superseded

Post-`06`, real-data testing (in-chat, not a formal notebook re-run) found that a
hard N-window of *any* size — 5, 10, or 20 — produces a "cliff-edge" artifact: a
strong result contributes full (decayed) weight right up until it is the
(N+1)-th-most-recent competition, then vanishes entirely in one step, even with zero
actual change in a competitor's results. Concretely: Yiheng Wang's Performance Score
peaked at 0.463 immediately after winning WC2025, then cliffed to 0.154 — a 59%
single-step drop — the moment WC2025 aged out of his N=10 window, despite winning
every competition before and after with no decline. Performance Score has since been
redefined to drop the hard N-window entirely, using half-life weighting over full
career history instead (see `CLAUDE.md`'s Performance Score section). This also
correlates better with true current standing: spot-checked against a top-30-by-
official-world-rank cohort, Spearman ρ against official world rank rose from 0.145
(N=10) to 0.358 (full-career half-life). **N-selectability (5/10/20) is retired** —
there is no longer an N to choose on the website. The finding above (N=10 beat N=5
under the old hard-window design) remains accurate as a record of why that design
was unstable; it just no longer describes the shipped mechanism.

## 5. Half-Life Parameter Test (`05_half_life.ipynb`)

Performance Score weights each Competition Rating in the last-N window by
`0.5 ^ (days_since_competition / half_life_days)`. Unlike N, `half_life_days` is not
a user-selectable website setting — `CLAUDE.md` calls for a single fixed value,
either 365 or 730. N is held fixed at 10 (§4) throughout this analysis.

### Why not adopt SCR's `0.99^days` decay instead

Speedcube Ratings' recency weight, `0.99^days_since`, is not a different formula from
ours — any `0.99^days` decay can be rewritten as `0.5^(days/H)` with
`H = ln(0.5)/ln(0.99) ≈ 69 days`. Adopting it would just mean setting
`half_life_days ≈ 69`, a third and much more aggressive candidate than the two
`CLAUDE.md` specifies. That value doesn't fit this project: SCR pairs its 69-day
recency weight with a *separate*, explicit inactivity-decay mechanism, on the
assumption that competitors compete often enough for a 69-day half-life to be barely
noticeable. `CLAUDE.md` explicitly rejects that model ("no inactivity penalty —
rating freezes until the competitor attends another competition"), and §3 already
documented real, elite competitors (Caio Sato, Seung Hyuk Nahm) who go many months
between competitions for structural reasons tied to their local competitive scene,
not lack of skill. A 69-day half-life would treat that normal gap as most of a
career's worth of decay. This analysis therefore tests between the project's own two
intended candidates, 365 and 730, rather than importing SCR's constant.

### Aggregate ranking stability is high either way

Across the same top-100-by-world-rank 3x3x3 universe used in §3–§4 (101 competitors
after ties), Performance Score (N=10) was computed under `half_life_days=365` and
`half_life_days=730`:

| Comparison | Top-10 overlap | Spearman rank correlation | Mean \|rank shift\| (max) |
|---|---|---|---|
| N=5 vs. N=10 (§4, for reference) | 6/10 | 0.764 | 14.38 (64) |
| HL=365 vs. HL=730 | 9/10 | 0.994 | 2.04 (12) |

Half-life is a far gentler lever than N for this population. Most top-100 competitors
compete often enough that their last-10-competition window is tightly clustered in
time — e.g. Yiheng Wang (world rank #1), whose last 10 competitions span just 59
days, shows only a 0.84% relative difference in Performance Score between the two
half-lives.

### Sensitivity concentrates in sparsely-competing histories

Where a competitor's last-10-competition window is spread across a long stretch of
calendar time, the two half-lives diverge more (confirmed by a clear positive
correlation between window span and relative HL sensitivity across the group).
**Yezhen Han** (world rank #49) illustrates this concretely: inactive for 881 days
(~2.4 years) as of the snapshot date, with a last-10-window spanning 1561 days, their
Performance Score differs by 14.2% between the two half-lives — enough to swing
their rank from 2nd to 8th in the group. Because their strongest results came right
before they stopped competing, the shorter half-life (365) weights those more
heavily relative to older results in the same window, producing a higher frozen
rating than the longer half-life (730), which spreads weight more evenly across the
full multi-year window.

This also confirms a property of the formula itself: normalized weighting means
extending the evaluation date past a competitor's last competition multiplies every
weight in their window by the same constant, which cancels out of the weighted
average. Performance Score is therefore mathematically frozen the instant someone
stops competing — verified directly for all 101 top-100 competitors (0 mismatches
across 202 checks comparing evaluation at a shared snapshot date vs. each person's
own last competition date). The half-life choice only affects *which* frozen value a
long-inactive competitor is left with, based on how their pre-inactivity window was
shaped — not whether their rating keeps decaying while they're away, which it never
does under either value.

### The comeback case

The clearest test of "active vs. 1-2-years-inactive" is a competitor who genuinely
returns after a long gap. **Nikodem Buda** took a real 421-day break (2024-05-31 to
2025-07-26 — well clear of the COVID-era competition hiatus that dominates most
large gaps in the dataset) and came back with a strong result. Right at his comeback
competition, `HL=365` already rates him noticeably higher than `HL=730` (0.0765 vs.
0.0533, N=10) because it lets a strong comeback result outweigh a weaker pre-gap
history faster; `HL=730` is slower to move a competitor off their established
pre-gap level, whether the new result is better or worse.

### Decision

`half_life_days = 730`. Aggregate rankings are stable under either value, so the
deciding factor is how each treats the minority of competitors with sparse or
gapped competition histories — and 730 is the more defensible choice there. It
aligns with the WCA World Championship's 2-year cycle (`CLAUDE.md`), and it is the
more conservative option for a system that explicitly promises no inactivity
penalty: it anchors a competitor's frozen rating closer to their established
pre-gap level rather than letting a single comeback result swing it as fast as
`HL=365` would. This mirrors the reasoning behind defaulting N to 10 rather than 5
(§4) — favor stability against the ordinary, often structural, irregularity of WCA
competition schedules over maximum responsiveness to the single most recent result.
Unlike N, half-life is not user-selectable, so this is a fixed system constant.

## 6. Rating Distribution (`06_rating_distribution.ipynb`)

`CLAUDE.md` asks whether the raw Career and Performance Score numbers are
human-readable for the website, and whether the two ratings behave differently across
events. The spec's minimum bar is one comparison event beyond 3x3x3 (e.g. 2x2 or FMC);
this analysis goes further and computes the full distribution — every competitor who
has ever done the event, not a top-N slice — for **all 17 current WCA events**
(everything in `WCA_export_events.tsv` with `rank < 900`, i.e. excluding the four
deprecated events `333ft`, `333mbo`, `magic`, `mmagic`).

### The typical competitor's raw rating is slightly negative, in every event

The headline result was not anticipated going in: for 3x3x3, median Career Rating
across all 280,123 competitors who have ever competed in the event is **-0.051**, and
median Performance Score is **-0.033**. This is not a 3x3x3 quirk — every one of the
17 events has a Career Rating median that is negative or exactly zero (the three BLD
events, `444bf`/`555bf`/`333mbf`, land on exactly 0 because a majority of their
sparse, casual competitor base has DNF'd every attempt they've ever made, and
`exclude` mode gives an all-DNF history a Career Rating of exactly 0).

The mechanism is a direct, intended consequence of the formula, not a bug. `1/time` is
convex: in any round, the few competitors *ahead* of you tend to be disproportionately
fast, so they contribute outsized Base Scores to what gets subtracted (`sum_ahead`),
while the more numerous competitors you beat are only mildly slower on average and
contribute smaller Base Scores to what gets added (`sum_beaten`). The position at
which Round Score breaks even is therefore *above* the field's position-median — a
competitor needs to out-finish more than half the field by count to expect a
nonnegative Round Score, not merely finish in the top half. Combined with the fact
that 82.8% of all-time 3x3x3 competitors are provisional (fewer than 5 competitions,
mostly casual one-off attendees who skew below the field average), the population-wide
median lands slightly negative.

### Career Rating gets *more* negative before it gets better

Splitting 3x3x3 competitors by how many competitions they've attended surfaces a
second, more counterintuitive pattern. Median Career Rating does not improve steadily
with experience — it **worsens** from -0.03 (1 competition) to a trough of -0.29
(10-19 competitions), and only turns positive at 50+ competitions (+1.42, though even
there 37.8% of that group are still negative):

| Competitions | n | Median Career Rating | Median Performance Score | % negative Career Rating |
|---|---|---|---|---|
| 1 | 146,173 | -0.034 | -0.034 | 97.4% |
| 2-4 | 85,852 | -0.086 | -0.035 | 94.4% |
| 5-9 | 27,351 | -0.196 | -0.032 | 86.2% |
| 10-19 | 12,681 | -0.288 | -0.021 | 72.9% |
| 20-49 | 6,313 | -0.179 | -0.001 | 55.3% |
| 50+ | 1,753 | +1.417 | +0.025 | 37.8% |

The reason is mechanical: Career Rating is a cumulative **sum**, not an average, and
a below-field-average competitor's typical single-competition contribution is itself
negative (per the mechanism above). Attending more competitions without meaningfully
improving doesn't dilute that contribution, it accumulates it, digging the running sum
deeper. The eventual flip to positive at 50+ competitions reflects a strong selection
effect: only 1,753 of 280,123 3x3x3 competitors have ever attended that many
competitions, and persisting that long is itself evidence of a competitor who improved
enough (or had enough standout results) to outweigh their earlier competitions.

Performance Score, by contrast, tells a clean story, because it's an average of the
last N results rather than a lifetime sum: its median improves steadily and
monotonically with experience across the same buckets (-0.034 -> -0.035 -> -0.032 ->
-0.021 -> -0.001 -> +0.025). This matches intuition directly — Performance Score
reflects current skill level, and competitors still competing after dozens of
competitions tend to have gotten faster.

### Human readability

Aside from the sign, the raw numbers are exactly the small, few-decimal figures
`CLAUDE.md` was checking for: 3x3x3 Career Rating spans roughly -21 to +36 even at the
extremes, Performance Score roughly -1.2 to +0.5. Both display naturally at 2-3
decimal places with no offset or multiplier needed. Both distributions are heavily
right-skewed (confirmed via log-scaled histograms), consistent with most competitors
attending only a handful of competitions while a small elite tail attends dozens.

What the negative-median and worsening-before-improving results add is a **product/UX
consideration, not a formula defect**: for the large majority of registered
competitors, the honest, mathematically-correct Career Rating is a small negative
number, and it can get *more* negative for a while even as a competitor keeps showing
up and trying. That's the formula doing exactly what `CLAUDE.md` asks it to do
("rewards both fast solving and finishing ahead of strong opponents") — a
below-average result correctly nets negative, and a sum of below-average results
correctly nets more negative — but a competitor watching their Career Rating drift
further negative every time they compete is a real motivational/framing risk for the
website. Candidate mitigations for the website build (not the formula): pair the raw
rating with field-percentile context, lean on the "provisional" tag `CLAUDE.md`
already specifies for the <5-competition group, and/or give Performance Score (which
tracks improvement cleanly) more visual prominence than Career Rating until a
competitor has enough competitions for the cumulative sum to reflect their current
level.

### Cross-event scale comparison

Computing the same distribution for all 17 current events confirms Career and
Performance Score are not comparable across events, and quantifies by how much.
`CLAUDE.md`'s Base Score is `1 / effective_value`, and `effective_value` is a
different physical quantity per event — centiseconds for every `time`-format event, a
small integer move count for `333fm` (`number` format), and the WCA's encoded
multi-blind score for `333mbf` (`multi` format, in the hundreds of millions to
billions) — so the scale of `1/value`, and everything computed from it, was expected
to shift accordingly.

Because every event's median is negative or zero (previous section), medians can't be
used for a cross-event magnitude comparison — there is nothing meaningful to take a
ratio of. The `max` columns (the ceiling any real competitor has actually reached) are
unambiguous and positive, so they're the right basis for comparing scale:

| Event | Format | Competitors | Career Rating max | Performance Score max |
|---|---|---|---|---|
| 222 | time | 184,368 | 64.04 | 1.102 |
| 333 | time | 280,123 | 36.24 | 0.533 |
| pyram | time | 127,864 | 27.71 | 0.626 |
| 333fm | number | 16,238 | 25.25 | 0.834 |
| skewb | time | 72,477 | 25.02 | 0.662 |
| 333oh | time | 74,869 | 7.75 | 0.173 |
| clock | time | 32,284 | 6.41 | 0.212 |
| sq1 | time | 26,097 | 5.32 | 0.102 |
| 444 | time | 87,860 | 5.02 | 0.102 |
| 555 | time | 43,722 | 1.75 | 0.035 |
| minx | time | 38,458 | 1.03 | 0.030 |
| 333bf | time | 19,908 | 1.01 | 0.017 |
| 666 | time | 18,828 | 0.41 | 0.011 |
| 777 | time | 15,888 | 0.26 | 0.006 |
| 444bf | time | 3,615 | 0.039 | 0.00085 |
| 555bf | time | 2,151 | 0.010 | 0.00026 |
| 333mbf | multi | 6,710 | 1.29e-6 | 4.24e-8 |

`333mbf` is the extreme outlier: its Career/Performance Score ceiling is roughly
26-50 million times smaller than 2x2x2's (the widest event), a direct consequence of
its encoded `effective_value` running to the hundreds of millions/billions. Even
excluding `333mbf` entirely, the ceiling still spans about 4,000-6,300x between the
widest (2x2x2) and narrowest (5x5x5 Blindfolded) remaining events — `333fm` sits at
the opposite extreme from `333mbf` for the opposite reason (a small integer move count
lands `1/value` an order of magnitude larger than any `time` event), and within
ordinary `time` events the ceiling tracks each event's typical raw centisecond value
(slower events like `777`/`555bf` score much smaller than fast, high-volume events
like `pyram`/`skewb`/`222`). Competitor count also varies by two orders of magnitude
across events (280k+ for 3x3x3 down to ~2,000 for 5x5x5 Blindfolded), compounding the
raw-value effect on how large a well-attended round's summed Base Scores can get.

### Decision

No formula change for either finding. The per-event scale difference is exactly what
`CLAUDE.md`'s "no normalization across events" rule already anticipates, and the
negative-median/worsening-before-improving result is the formula correctly doing what
`CLAUDE.md` asks it to do — penalizing a below-field-average result, and accumulating
that penalty over a sum-based career metric, is intentional design, not a defect. Both
findings translate into concrete requirements for the website build rather than the
rating computation: (1) **per-event number formatting** — a single fixed decimal
precision will not work for every event; `333mbf` needs many more decimal places (or a
dedicated display multiplier) to avoid rendering as an indistinguishable string of
zeros, and `333fm` can safely use fewer than `time` events — and (2) **careful framing
of Career Rating for competitors still building experience**, since the honest,
correctly-computed number can look and feel worse the more a moderately-experienced
competitor participates, even without any change in their underlying skill.

### Summary (plain language)

1. **Career Rating starts negative and stays negative for most competitors, for a
   long time.** It isn't about winning — it's a cumulative sum of how much
   base-score-weight you finished ahead of versus behind, across every competition
   you've ever attended. A competitor who is consistently below the field average
   digs that sum deeper with every additional competition, rather than diluting it.
   The median only crosses into positive territory around 50+ competitions, and even
   there, 37.8% of that group are still negative — 50+ competitions is a strong
   correlate of "long career with real improvement," not a guarantee of it.
2. **Performance Score is not simply positive "for good solvers"** — its median is
   negative overall too, same as Career Rating. What's different is that it tracks
   *current* form cleanly and monotonically as experience grows (-0.034 -> -0.001 ->
   +0.025 across the same competition-count buckets), because it's an average of
   recent results rather than a lifetime sum. A competitor who has become decent can
   have a strongly positive Performance Score while their Career Rating is still
   deeply negative from years of earlier results — the two numbers are correctly
   answering different questions ("how good are you right now" vs. "what have you
   accumulated over your whole career"), per `CLAUDE.md`'s original design intent.
3. **There is no standard scale across events, and it's not just "some events take
   longer than others."** Ordinary timed events alone span about two orders of
   magnitude for exactly that reason (2x2x2 solves in seconds, 7x7x7 in minutes), but
   the two true extremes are structural: `333fm` scores by move count instead of time
   (pushing its scale larger than any timed event), and `333mbf` scores by the WCA's
   encoded multi-blind value in the hundreds of millions to billions (pushing its
   scale tens of millions of times smaller than everything else). The underlying
   driver is that different events feed three fundamentally different kinds of raw
   numbers into the same `1/value` formula — time, move count, and encoded score —
   not merely "faster vs. slower."

## 7. Performance Score Formula Validation (`07_performance_recency.ipynb`)

This notebook was originally scoped to design **Live Rating** — the public,
cross-competitor rating for the site-wide leaderboard and competition seeding. That
work is **deferred to Phase 3** (see `CLAUDE.md`'s "Live Rating / Seeding —
DEFERRED" section and `.claude/memory/project_phase3_prediction.md`): every
accumulation-based candidate tested is structurally gated by opponent access, and
closing that gap needs a prediction model, not another rating formula. The notebook
was repurposed instead to formalize a decision made in-chat with ad-hoc scripts
rather than through this project's normal process: Performance Score's redesign from
a hard N-window (`04_n_parameter.ipynb`, N=10 default) to a half-life-weighted
average over a competitor's **full career history with no window at all**.

### Reproducing the cliff-edge artifact

The motivating case, reproduced with real dates and values: **Yiheng Wang** (world
rank #1)'s old-design Performance Rating (N=10, half_life=730) peaks at **0.463**
immediately after WC2025 (2025-07-03) — then drops to **0.154**, a 67% single-step
fall, the instant WC2025 exits his 10-competition window (at HKRCU 20th Anniversary
2025, 2025-09-20), despite winning every competition in between with no actual
decline in results. The shipped full-career formula never produces this: it peaks
lower (0.289, since one huge result is diluted across a much larger denominator) and
glides down smoothly (0.289 → 0.267 over the same span) instead of cliffing. A milder
second instance of the same pattern appears around WC2023 in the same competitor's
history (0.310 → 0.193), confirming this is a structural property of any hard
N-window rather than a one-off artifact of this particular case.

### The correlation claim does not replicate at proper scale

`CLAUDE.md` previously cited Spearman ρ=0.145 (old N=10) vs. ρ=0.358 (full-career)
against official world rank, from a quick in-chat spot check against a top-30 cohort.
Redone properly here — every 3x3x3 competitor with an official world rank
(`WCA_export_ranks_average.tsv`), n=274,171, evaluated at a single shared snapshot
date (2026-06-27, matching `04`/`05`'s methodology) — the improvement does not hold
up:

| Formula variant | Full population (n=274,171) | Established only, ≥5 comps (n=48,094) |
|---|---|---|
| Old N=10, half_life=730 | 0.237 | 0.655 |
| Full-career, half_life=365 | 0.239 | 0.651 |
| Full-career, half_life=730 (shipped) | 0.234 | 0.649 |

(Values are agreement with official standing, i.e. `-1 × Spearman ρ` against
`world_rank`, since lower `world_rank` is better.) All three formula variants land
within a narrow, statistically indistinguishable band at both population scales
tested — nothing close to a 0.145-vs-0.358 gap. The most likely explanation for the
original number: a top-30 cohort is a severely restricted range (every member is
already elite by definition), which both shrinks Spearman ρ and makes it far
noisier — a difference that looks large on 30 points does not survive being measured
on the full population. This is a genuine correction to `CLAUDE.md`, not a reason to
reverse the redesign — see below for why the redesign still holds up on its own
merits.

### `half_life_days=730` still holds up

Re-running `05_half_life.ipynb`'s top-100-by-world-rank stability check under the
full-career formula instead of the old N=10-paired design: top-10 overlap 9/10,
Spearman rank correlation 0.986, mean |rank shift| 3.76 (max 13) between HL=365 and
HL=730 — essentially unchanged from `05`'s original N=10-paired finding (9/10, 0.994).
Dropping the N-window didn't change the half-life conclusion; 730 remains a
reasonable, conservative default given it's now the sole recency mechanism, and there
is no evidence here to revisit it.

### The field-size/opponent-access limitation, confirmed at the individual level

| Competitor | Official world_rank | Old N=10 rank | Full-career rank (shipped) | Competitions |
|---|---|---|---|---|
| Tanish Dhiman | #437 | #1 / 274,171 | #11 / 274,171 | 43 |
| Yiheng Wang | #1 | #254 / 274,171 | #45 / 274,171 | 117 |
| Max Park | #13 | #262 / 274,171 | #150 / 274,171 | 204 |

All three numbers match `CLAUDE.md`'s existing claims exactly. Tanish Dhiman narrows
from literally #1 of the entire 3x3x3 population under the old hard-window design to
#11 under full-career — a real improvement, but still absurdly overranked relative to
his true standing. Yiheng Wang and Max Park both move closer to where they belong
(#254→#45 and #262→#150) without fully closing the gap.

The interesting nuance: these three specific cases move in the correct direction
under the redesign even though the *aggregate* correlation above barely moves. That's
not a contradiction — a smoother formula is less prone to letting one huge recent
result dominate a rating (exactly what the cliff-edge fix addresses), which helps
individual cases like these, without meaningfully changing the population-wide
relationship between accumulation-style ratings and true standing. This is a
field-access/opportunity problem, not a windowing or recency problem — no shape of
accumulation formula was ever going to close it, which is exactly why Live Rating is
deferred to Phase 3's prediction-model approach rather than another iteration on this
formula.

### Decision

**Confirmed**: full-career half-life weighting (`half_life_days=730`, no N-window) as
Performance Score's shipped formula. The cliff-edge fix is real, reproduced with
exact real-data numbers, and sufficient justification on its own. The correlation
improvement originally claimed in-chat does not hold up under a properly scaled test
and should be treated as corrected rather than cited as supporting evidence going
forward — `CLAUDE.md`'s Performance Score section needs that number fixed. No formula
change beyond what was already shipped; this notebook is a validation, not a
revision.

### Addendum: this decision has since been superseded — aggregation retired entirely

**Everything above in §7 is accurate as a record of what was tested and found — the
cliff-edge reproduction, the corrected correlation numbers, and the field-access
findings all still stand.** What changed, in a follow-up in-chat discussion the same
day, is the conclusion drawn from them. The "confirmed" decision above kept an
aggregated, half-life-weighted Performance Score as the shipped formula. Further
real-data investigation immediately afterward found that *any* aggregated version of
Performance Score — regardless of shape — has the same underlying flaw, and the
formula has since been retired in favor of a much simpler design with no aggregation
at all. This addendum documents why, in enough detail to explain to users on the
website (this was written with that eventual audience in mind, not just as an
internal note).

#### The problem, in concrete numbers

A rating built by averaging a competitor's Competition Ratings over time — no matter
how that average is shaped — rewards competing *less*, not more, once a competitor
has one standout result. Real examples, computed directly from the dataset:

- **Xudong Liu** has competed exactly once (Foshan Open 2026). His single Competition
  Rating, 0.437, *is* his Performance Score — there's nothing else to average it
  against. That alone puts him at Performance Score rank **#2 of 274,171** ranked
  3x3x3 competitors.
- **Jiahao Zhu** has 7 competitions, two of which were World Championships (WC2023:
  0.73, WC2025: 1.53 — both driven by placing well, though not winning, in
  enormous fields: 91st of 1,823 in WC2025's first round). Averaging those 7 results
  together still nets 0.517 — **Performance Score rank #1**, ahead of every full-time
  professional competitor in the sport.
- **Yiheng Wang** — official world rank #1, the sport's reigning World Champion, 117
  competitions — has a *higher* single best result than either of the above (2.47 at
  WC2025) but a Performance Score of just 0.281 (**rank #45**), because that peak gets
  averaged against 116 other results, most of them far more ordinary. The more he
  competes, the more his average gets pulled toward "typical," not "best."
- The mechanism generalizes past these three names: only **7 of the top 30 by
  Performance Score also appear in the top 30 by official world rank.** Several of
  the other 23 have official world ranks in the thousands or tens of thousands,
  reached on 1-5 competitions total.

This is not a bug introduced by one specific formula choice. It was tested and found
true under three genuinely different aggregation shapes, in this order:

1. **A fixed sliding window of the last N competitions** (`04_n_parameter.ipynb`,
   N=5/10/20) — a strong result contributes full weight right up until it is the
   (N+1)-th most recent competition, then vanishes in a single step. A competitor who
   *keeps competing* eventually pushes their own best result out of the window; a
   competitor who *stops* right after a big result keeps it in the window forever,
   since there's nothing more recent to push it out.
2. **A half-life-weighted average over full career history, no window**
   (`05_half_life.ipynb`, this section above) — removes the hard cliff-edge, but not
   the underlying issue. Half-life decay by itself doesn't even directly cause the
   problem — what matters is the *denominator*: every additional competition a person
   attends adds more total weight to average against, diluting any single result's
   share. A competitor who competes constantly keeps diluting their own peak, while a
   competitor who stops keeps 100% of a peak's share forever. Same math, opposite
   outcomes, depending only on whether someone keeps showing up.
3. **Sample-size/confidence-based shrinkage, Glicko-style uncertainty, and outlier
   capping** were all considered as possible corrections (not built) and rejected —
   each one either reintroduces an inactivity penalty this project already ruled out
   (`05_half_life.ipynb`'s no-inactivity-penalty finding), requires an arbitrary
   tuning constant with no principled way to set it, or only narrows the gap without
   closing it — the same "narrows, doesn't close" outcome the field-access findings
   above already showed for half-life weighting itself.

#### Why this can't be "fixed" the way a chess rating is

The instinct to reach for something like a chess Elo rating is natural, but doesn't
transfer to this sport, for two structural reasons:

1. **Cubing rounds are ranked fields, not 1-on-1 matches.** A cubing round ranks
   everyone from 1st to Nth simultaneously (like a race or a golf tournament), not a
   sequence of pairwise games. Multi-competitor rating systems for exactly this
   situation do exist (Plackett-Luce, and Microsoft's TrueSkill, its modern
   multiplayer descendant) — so this by itself isn't disqualifying.
2. **Chess has no objective measurement of skill — cubing does.** A chess win only
   means something relative to the specific opponent faced; that's the entire reason
   Elo-style rating exists, as a way to infer a hidden number from relative outcomes
   when there's nothing to directly measure. Cubing has an objective, continuous
   measurement — the time itself — so building a relative-comparison rating (Elo,
   TrueSkill, or this project's own Round-Score-based formula) throws away exactly
   the advantage cubing has that chess never did. Modeling each competitor's actual
   time distribution directly — which is what a simulation does — uses that
   advantage instead of discarding it.

Put simply: it's not that this project failed to find the chess-equivalent rating for
cubing. It's that cubing was never going to need one, because it has better data than
chess ever had, and forcing an Elo-shaped answer onto it means giving that advantage
up for nothing.

#### The actual answer: simulation, not another rating formula

The question this exercise was originally trying to answer — "how do I rank
competitors by current performance, especially for big competitions" — is a real,
answerable question. It's just not answerable by summing or averaging past results in
any shape. It's answered by simulation: fit each competitor's own solve-time
distribution from their real history, simulate outcomes from those distributions
directly, and read off both a win probability and an estimated time range. This uses
the actual time data instead of discarding it down to win/loss order the way any
rating formula (ours or a chess-style one) would.

This is not a novel technique invented for this project — it's standard practice in
track-and-field/athletics performance modeling, and as of this writing it has already
been built, publicly, for exactly this sport: `wca-odds-next`
(github.com/mckeenicholas/wca-odds-next, live at odds.nmckee.org) fits a skew-normal
distribution per competitor from their real solve history, using the same half-life
recency weighting this project already uses elsewhere, with DNF modeled as a separate
probability rather than folded into the time distribution. Verified directly from its
source. Since a working implementation of this approach already exists, this
project's Phase 3 plan (see `.claude/memory/project_phase3_prediction.md`) is now an
integration/reuse decision rather than a build-from-scratch one — Bradley-Terry/
Plackett-Luce was also considered for this role and set aside, since it only uses
finish order and structurally cannot produce a time-range estimate no matter how it's
tuned.

#### What this means for the shipped system

**Performance Score is retired as an aggregated, continuously-updating number.** What
replaces it is much simpler: **Performance Rating**, defined as a competitor's
Competition Rating shown per-event — exactly the value this project already computes,
just displayed as a per-competition history/chart rather than blended into one
running score. This is analogous to a chess tournament's own "performance rating" —
a per-event figure, not a career-spanning blend — and it is not used for ranking or
cross-competitor comparison anywhere in this system. `half_life_days`, the retired
N-window, and every function built around them (`04_n_parameter.ipynb`,
`05_half_life.ipynb`, this notebook) remain in the codebase and in this report as a
record of what was tried and why it didn't work — not deleted, since the next person
to suggest "what if we just add a window" or "what if we just tune the half-life"
should be able to see it was already tried, with real data, and why it failed.

**This project does not build a leaderboard or standings feature at all.** Two
ratings ship: Career Rating (lifetime, cumulative) and Performance Rating
(per-competition, no aggregation). Neither answers "who's best right now" — that
question is answered either by WCA's own existing official ranking (personal best
average/single — the `world_rank` used as ground truth throughout this report) for
anyone who wants the simplest possible answer, or by Phase 3's simulation-based
standings for a fuller, probabilistic one. `09_stability_check.ipynb`, originally
planned to test how sensitive a half-life-weighted Performance Score is to one bad
competition, is no longer applicable — there is no longer an aggregated, decaying
number for a bad result to destabilize — and has been dropped from the analysis plan.

#### Second addendum (2026-07-12): a chess-Elo rating, designed properly this time, reaches the same conclusion

The argument against chess-style rating above was reached by pointing out what a naive
port of Elo would get wrong. A fair objection to that argument is that it only shows a
*naive* port fails — not that every possible chess-Elo-shaped design would. So the
question was revisited from the other direction: design the best version of a
chess-Elo rating actually achievable for this sport, in good faith, and see where it
leads.

The first design considered kept the "start everyone at 0, add or subtract based on
whether they finished above or below the field" instinct, but used each round's
mean and standard deviation of Base Scores to score performance rather than
comparing directly to the field's summed Base Scores. This was rejected before it was
built: it rewards a strong competitor for beating a weak field by exactly the field's
own homogeneity, which is backwards from real chess Elo, where beating a weak,
expected-to-lose opponent nets close to zero. A field that happens to be tightly
clustered (everyone solving at a similar, possibly slow, pace) produces a small
standard deviation, which inflates the z-score of any outlier regardless of the
absolute size of the skill gap — the reward becomes a function of field homogeneity,
not the real gap in ability.

The second design was closer to genuine multiplayer Elo: a per-round expected win
probability against every other competitor, from which `actual − expected` is summed
across all pairwise matchups to update a running rating. The open question was where
"expected" comes from. Deriving it the way chess does — purely from the difference
between two abstract rating numbers — was rejected for the same reason argued above:
it discards the actual time gap between two competitors, the exact objection already
raised against porting chess-Elo to this sport. Deriving "expected" instead from each
competitor's own fitted time distribution (mean, variance, ideally skew, given from
the same skew-normal shape used by the simulation approach below) keeps real time data
in the update, and was the version carried forward.

Cold start was the remaining design question: what distribution should a brand-new
competitor start with, before any of their own results exist? A prior centered on the
*specific competition's registered field* was considered and rejected — it makes a
competitor's opening rating swing depend on which competition they happened to debut
at, penalizing (or inflating) a genuine prodigy's first result purely because of who
else signed up alongside them, which is the field-access/opponent-composition bias
already documented above in a different form. A prior derived from *other events* the
same competitor has already done was also rejected, since skill does not reliably
transfer between sufficiently different events (a fast 3x3x3 solver with no Square-1
practice is not meaningfully predicted by their 3x3x3 numbers). The prior that survived
scrutiny is the *global population* distribution for that event — informative enough
to be a reasonable starting guess, but agnostic to which specific competition or
opponents a debut happens to occur against — updated via ordinary Bayesian updating,
so a first result far from the population prior (e.g. an exceptionally fast debut
average) shifts the posterior sharply on its own, without requiring several
competitions to "climb" the way a fixed low starting score would force.

Once expectation is derived from a real fitted distribution rather than an abstract
rating number, though, the point-tally layer itself becomes the weak link. A running
total of `actual − expected` deltas is a summary built by compressing a real,
information-rich distribution down to a single per-round win/loss-shaped signal and
then reconstructing an estimate from that summary — strictly lossier than simply
keeping and reading the distribution directly. Removing the point tally and reporting
the distribution itself instead — a current point estimate, a spread/consistency
figure, a trajectory of the point estimate over a career, and on-demand pairwise or
whole-field win probabilities computed by comparing distributions — turns out to
be functionally identical to the simulation approach already described above
(`wca-odds-next`'s skew-normal fit, half-life recency weighting, outlier trimming, and
Monte Carlo simulation for win probability and time-range estimates). This was reached
independently, starting from "how do we build a fair chess-Elo," not from the
simulation literature — arriving at the same design from the opposite direction is a
stronger form of confirmation for the "simulation, not another rating formula"
conclusion above than simply restating it would have been.

One refinement surfaced in this exercise that the existing simulation implementation
does not appear to address: `wca-odds-next`'s documented distribution fit uses
method-of-moments directly on a competitor's real results, which is not well-defined
or numerically stable for a competitor with only one or two results — exactly the
population-prior Bayesian cold start worked out above would be a natural fix. This is
noted for whoever carries out the Phase 3 integration (`.claude/memory/project_phase3_prediction.md`),
not a build task for this project.

A separate, practical point surfaced in the same discussion, worth recording for the
"why doesn't this site rank me" messaging the shipped website needs (see the Project
Overview scope note): a personal best average is a single extreme order statistic —
by definition the best result a competitor has ever produced — and is therefore
subject to regression to the mean. A competitor who performs closer to their typical
result immediately after a PB has not necessarily declined; a PB is, by construction,
already an unusually good sample from that competitor's own distribution of results,
and a return to a more typical result is the statistically expected next step, not a
symptom of anything real changing. This is a concrete, explainable reason the
simulation-based estimate (built from the full recent spread of a competitor's
results, with recency weighting and outlier trimming) is a better answer to "how good
am I right now" than a personal best average alone — not just a fuller one.

**Conclusion**: no new rating or prediction mechanism is introduced by this exercise.
It independently reconfirms, via a different route, that this project ships exactly
two ratings and no leaderboard, and that Phase 3's answer to "who's best right now" is
correctly scoped as an integration with an existing simulation tool rather than a
rating formula of any shape, chess-inspired or otherwise.

## 8. Display Scale (`08_display_scale.ipynb` — resolved in-chat, documented as a note in the notebook rather than a full analysis)

**Decision: show the raw Career Rating / Performance Rating number as-is.** No
`display = raw * scale_e + offset_e` linear transform, no `BASE`/`UNIT` constants, no
conversion to whole numbers.

This resolves both open questions §6 raised, by taking the simplest option already on
the table for each rather than a new mechanism:

- **Bottom (negative values)**: shown honestly, unsoftened (the plus/minus-style
  option) rather than re-centered against an Elo-style baseline. `06` found the
  lowest Career Ratings belong to some of the dataset's most dedicated, longest-
  tenured competitors (e.g. Chris Martin, 277 competitions), not casual one-off
  beginners — raw display keeps that honest rather than obscuring it.
- **Top (growth rate)**: linear and unbounded, same as the raw number already is —
  no soft compression. An all-time-great career can show an arbitrarily large
  number, the same way a lifetime point/XP total would.

The one real formatting need that survives this decision is **per-event decimal
precision**, not a scale transform. §6's cross-event table found raw magnitude spans
roughly 26-50 million× between events — `333mbf`'s Career Rating ceiling is `~1.29e-6`
(its encoded-value `effective_value` runs to the hundreds of millions/billions) versus
`64.04` for `222` — so a single fixed decimal-place count won't render every event
legibly; `333mbf` (and to a lesser extent `444bf`/`555bf`) needs either many more
decimal places or scientific notation to avoid rendering as `0.000`. Ordinary
`time`-format events and `333fm` are already comfortably readable at 2-3 decimal
places with the raw numbers §6 already reported (e.g. `-0.051`, `36.24`, `1.102`) —
no formatting work needed there.

**Why no real-data pipeline run**: unlike §1-§7, this question didn't need new
real-data validation — `06_rating_distribution.ipynb` already computed the
min/max/median figures needed to see the cross-event magnitude spread, and "don't
transform the number" has no parameters to calibrate or behavior to backtest against
real data. `08_display_scale.ipynb` documents the decision directly as a markdown
note, plus a small illustrative code cell that derives a suggested per-event decimal
count from `06`'s already-published max-value table (no data reload). With the
project wrapping up (see `CLAUDE.md`'s Project Overview scope note), that was enough
— no need to re-run the full pipeline for a non-transform decision.
`10_swiss_comparison.ipynb`'s planning content, added the same day, was removed for
the same reason — out of scope for this project, not a gap left to fill later.
