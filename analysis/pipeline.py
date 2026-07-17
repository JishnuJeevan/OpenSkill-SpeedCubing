"""
Chronological OpenSkill (Plackett-Luce) replay pipeline for WCA results.

For a given event, replays every round from the WCA public export in
chronological order, updating each competitor's (mu, sigma) via
`openskill`'s `PlackettLuce` model as it goes. See CLAUDE.md for the full
design rationale; this module implements Phase 1 of `todo.md` with the
placeholder defaults that phase calls for (tie handling: pass `pos` through
as-is; cold-start prior and tunable knobs: library defaults, not yet derived
from data).

Known limitation, not addressed here: WCA's export only records post-round
finishing position (`pos`), never the actual bracket pairings for
`format_id == 'h'` (Head-to-Head) rounds. Those rounds are folded into the
replay like any other round, using `pos` as the ranking. This is an
approximation of a single-elimination bracket's result, not the same signal
as a genuine free-for-all round, but is rare in the data (166 of ~6.7M
result rows as of the 2026-07-15 export, confined to a handful of 2026
competitions) and left as a known, accepted gap for now.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd
from openskill.models import PlackettLuce, PlackettLuceRating

DEFAULT_DATA_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "WCA_export_v2_196_20260715T000005Z.tsv"
)
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "output"

# Cold-start mu display anchor. 1500 is the conventional "starting Elo" used
# by most Elo-family systems (e.g. Lichess's population mean) — chess itself
# has no single universal number (FIDE/USCF derive a new player's first
# rating from early results rather than assigning a fixed one). This only
# re-anchors the display: OpenSkill's Plackett-Luce update is translation
# invariant in mu (holding sigma/beta/tau fixed), so changing this shifts
# every competitor's mu/ordinal by the same constant at every point in the
# replay — verified empirically, not just assumed — and changes nothing
# about relative ratings, spread, or convergence behavior.
DEFAULT_START_MU = 1500.0

RESULTS_COLUMNS = ["pos", "competition_id", "round_type_id", "event_id", "person_id", "format_id"]
COMPETITIONS_COLUMNS = ["id", "year", "month", "day"]
ROUND_TYPES_COLUMNS = ["id", "rank"]

Round = tuple[str, str, str, list[str], list[int]]


def load_results(data_dir: Path, event_ids: Iterable[str] | None = None) -> pd.DataFrame:
    df = pd.read_csv(
        data_dir / "WCA_export_results.tsv",
        sep="\t",
        usecols=RESULTS_COLUMNS,
        dtype={
            "pos": "int32",
            "competition_id": "category",
            "round_type_id": "category",
            "event_id": "category",
            "person_id": "category",
            "format_id": "category",
        },
    )
    if event_ids is not None:
        df = df[df["event_id"].isin(event_ids)]
    return df


def load_competitions(data_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(data_dir / "WCA_export_competitions.tsv", sep="\t", usecols=COMPETITIONS_COLUMNS)
    return df.rename(columns={"id": "competition_id"})


def load_round_types(data_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(data_dir / "WCA_export_round_types.tsv", sep="\t", usecols=ROUND_TYPES_COLUMNS)
    return df.rename(columns={"id": "round_type_id", "rank": "round_rank"})


def build_ordered_rounds(
    results: pd.DataFrame, competitions: pd.DataFrame, round_types: pd.DataFrame
) -> pd.DataFrame:
    """
    Attach each result's competition date and round-ordering rank, then sort
    into true chronological replay order: competition start date first,
    `round_types.rank` second. `round_types.rank` is WCA's own
    round-ordering column and is comparable across the export's two parallel
    round_type_id families (e.g. id 'h' and id '0' both mean "Qualification
    round" in different eras) — sorting on it directly is sufficient, no
    per-family mapping needed.

    Per-round dates aren't available (competitions only carry a start date),
    so within a single competition, rounds fall back to `round_rank` order.
    """
    merged = results.merge(competitions, on="competition_id", how="left")
    merged = merged.merge(round_types, on="round_type_id", how="left")
    return merged.sort_values(["year", "month", "day", "competition_id", "round_rank"], kind="stable")


def iter_rounds(ordered_df: pd.DataFrame) -> Iterator[Round]:
    """
    Yield one (competition_id, round_type_id, event_id, person_ids, positions)
    tuple per round, in the chronological order established by
    `build_ordered_rounds`. `groupby(sort=False)` preserves that order since
    rows belonging to the same round are already contiguous after the sort.
    """
    grouped = ordered_df.groupby(["competition_id", "round_type_id", "event_id"], sort=False, observed=True)
    for (competition_id, round_type_id, event_id), group in grouped:
        yield competition_id, round_type_id, event_id, group["person_id"].tolist(), group["pos"].tolist()


def replay_event(
    rounds: Iterable[Round], model: PlackettLuce | None = None
) -> tuple[dict[str, PlackettLuceRating], dict[str, int]]:
    """
    Chronologically replay every round through `model`, mutating one running
    rating per competitor. New competitors are seeded via `model.rating()`,
    i.e. the library's default prior — a placeholder until the population
    prior (todo.md Phase 2, item 04) is derived.
    """
    model = model or PlackettLuce()
    ratings: dict[str, PlackettLuceRating] = {}
    rounds_played: dict[str, int] = {}

    for round_ in rounds:
        person_ids, positions = round_[3], round_[4]
        if len(person_ids) < 2:
            # Plackett-Luce needs >=2 competitors to compare; a round with a
            # single entrant (e.g. lone registrant, rest DNS) has nothing to
            # rate against and is skipped.
            continue

        teams = []
        for person_id in person_ids:
            if person_id not in ratings:
                ratings[person_id] = model.rating(name=person_id)
            teams.append([ratings[person_id]])

        updated_teams = model.rate(teams, ranks=positions)

        for person_id, team in zip(person_ids, updated_teams):
            ratings[person_id] = team[0]
            rounds_played[person_id] = rounds_played.get(person_id, 0) + 1

    return ratings, rounds_played


def ratings_to_frame(
    ratings: dict[str, PlackettLuceRating], rounds_played: dict[str, int], event_id: str
) -> pd.DataFrame:
    rows = [
        {
            "event_id": event_id,
            "person_id": person_id,
            "mu": rating.mu,
            "sigma": rating.sigma,
            "ordinal": rating.ordinal(),
            "n_rounds": rounds_played[person_id],
        }
        for person_id, rating in ratings.items()
    ]
    return pd.DataFrame(rows).sort_values("ordinal", ascending=False).reset_index(drop=True)


def run(data_dir: Path, event_id: str, start_mu: float = DEFAULT_START_MU) -> pd.DataFrame:
    results = load_results(data_dir, event_ids=[event_id])
    competitions = load_competitions(data_dir)
    round_types = load_round_types(data_dir)
    ordered = build_ordered_rounds(results, competitions, round_types)
    model = PlackettLuce(mu=start_mu)
    ratings, rounds_played = replay_event(iter_rounds(ordered), model=model)
    return ratings_to_frame(ratings, rounds_played, event_id)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True, help="WCA event id, e.g. 333")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--start-mu",
        type=float,
        default=DEFAULT_START_MU,
        help=f"Cold-start mu for new competitors (default {DEFAULT_START_MU}; sigma/beta/tau stay at library defaults)",
    )
    parser.add_argument(
        "--out", type=Path, default=None, help="Output CSV path; defaults to analysis/output/<event>_ratings.csv"
    )
    args = parser.parse_args()

    out = args.out or DEFAULT_OUTPUT_DIR / f"{args.event}_ratings.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    frame = run(args.data_dir, args.event, start_mu=args.start_mu)
    frame.to_csv(out, index=False)
    print(f"Wrote {len(frame)} ratings for event {args.event!r} to {out} (start_mu={args.start_mu})")


if __name__ == "__main__":
    main()
