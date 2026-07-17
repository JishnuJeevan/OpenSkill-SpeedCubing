"""
Generate a self-contained, searchable HTML report from a pipeline ratings CSV
(see `pipeline.py`). Purpose: a quick, human-friendly way to eyeball the
Phase 1 replay output before the real Phase 2 validation notebooks exist —
not a substitute for that validation.

Usage:
    python analysis/report.py --event 333
    # reads analysis/output/333_ratings.csv (from pipeline.py), writes
    # analysis/output/333_ratings.html

The output is a single HTML file with the full ratings table embedded as
JSON and a small vanilla-JS search/sort/filter/paginate UI — no server, no
external assets, works by double-clicking the file.

Note: `best`/`average` values here are read straight from WCA's `best`
column in `ranks_single`/`ranks_average` and formatted as clock time
(assumes a "time" format event, e.g. 333). Revisit `format_time` when this
is reused for a "number" (333fm) or "multi" (333mbf) event.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from pipeline import (
    DEFAULT_DATA_DIR,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_START_MU,
    build_ordered_rounds,
    load_competitions,
    load_results,
    load_round_types,
)

EVENT_NAMES_COLUMNS = ["id", "name"]
PERSONS_COLUMNS = ["wca_id", "sub_id", "name", "country_id"]
RANKS_COLUMNS = ["person_id", "event_id", "best", "world_rank", "continent_rank", "country_rank"]
COUNTRIES_COLUMNS = ["id", "continent_id"]
CONTINENTS_COLUMNS = ["id", "name"]


def load_latest_persons(data_dir: Path) -> pd.DataFrame:
    """
    One row per `wca_id` with their current (highest `sub_id`) name and
    country — some competitors have multiple rows in `persons.tsv` from a
    recorded name or nationality change.
    """
    persons = pd.read_csv(data_dir / "WCA_export_persons.tsv", sep="\t", usecols=PERSONS_COLUMNS)
    persons = persons.sort_values("sub_id").drop_duplicates("wca_id", keep="last")
    return persons.drop(columns="sub_id")


def load_event_name(data_dir: Path, event_id: str) -> str:
    events = pd.read_csv(data_dir / "WCA_export_events.tsv", sep="\t", usecols=EVENT_NAMES_COLUMNS)
    match = events.loc[events["id"] == event_id, "name"]
    return match.iloc[0] if len(match) else event_id


def load_ranks(data_dir: Path, event_id: str, kind: str) -> pd.DataFrame:
    """`kind` is 'average' or 'single' — WCA's own official ranking, for comparison."""
    filename = f"WCA_export_ranks_{kind}.tsv"
    df = pd.read_csv(data_dir / filename, sep="\t", usecols=RANKS_COLUMNS, dtype={"event_id": "string"})
    return df.loc[
        df["event_id"] == event_id, ["person_id", "best", "world_rank", "continent_rank", "country_rank"]
    ]


def load_country_continent(data_dir: Path) -> pd.DataFrame:
    countries = pd.read_csv(data_dir / "WCA_export_countries.tsv", sep="\t", usecols=COUNTRIES_COLUMNS)
    continents = pd.read_csv(data_dir / "WCA_export_continents.tsv", sep="\t", usecols=CONTINENTS_COLUMNS)
    merged = countries.merge(continents, left_on="continent_id", right_on="id", suffixes=("", "_continent"))
    merged = merged.rename(columns={"id": "country_id", "name": "continent_name"})
    return merged[["country_id", "continent_name"]]


NULLABLE_INT_COLUMNS = {"wr", "cr", "nr", "single_cs", "average_cs"}


def _nullable_int_list(series: pd.Series) -> list:
    """
    Plain-Python None/int list, not a pandas Series: pandas' dtype inference
    (in .where(), .map(), even plain Series construction from a mixed
    None/int list) silently coerces `None` back to float `NaN` once any
    numeric value is present, which json.dumps then emits as a bare `NaN`
    token — invalid JSON that breaks JSON.parse() in the browser.
    """
    return [None if pd.isna(v) else int(v) for v in series]


def build_rows(
    ratings: pd.DataFrame,
    persons: pd.DataFrame,
    country_continent: pd.DataFrame,
    ranks_average: pd.DataFrame,
    ranks_single: pd.DataFrame,
) -> list[list]:
    merged = ratings.merge(persons, left_on="person_id", right_on="wca_id", how="left")
    merged["name"] = merged["name"].fillna(merged["person_id"])
    merged["country_id"] = merged["country_id"].fillna("")

    merged = merged.merge(country_continent, on="country_id", how="left")
    merged["continent_name"] = merged["continent_name"].fillna("")

    ranks_average = ranks_average.rename(
        columns={"best": "average_cs", "world_rank": "wr", "continent_rank": "cr", "country_rank": "nr"}
    )
    merged = merged.merge(ranks_average, on="person_id", how="left")
    merged = merged.merge(
        ranks_single.rename(columns={"best": "single_cs"})[["person_id", "single_cs"]], on="person_id", how="left"
    )

    merged = merged.sort_values("ordinal", ascending=False).reset_index(drop=True)
    merged.insert(0, "rank", merged.index + 1)
    merged["rating"] = merged["ordinal"].round(2)

    # wr/cr/nr (world/continent/country rank) are WCA's own official ranks by
    # average, all pulled from ranks_average.tsv — the HTML report picks
    # whichever of the three to display based on the continent/country filter
    # the user has selected (see the `rankmetric` column in the JS below).
    cols = [
        "rank",
        "person_id",
        "name",
        "country_id",
        "continent_name",
        "rating",
        "wr",
        "cr",
        "nr",
        "single_cs",
        "average_cs",
        "n_rounds",
    ]
    # Not merged[cols].values.tolist(): building one homogeneous ndarray
    # across mixed-dtype columns upcasts everything to a common dtype too.
    per_column = [
        _nullable_int_list(merged[c]) if c in NULLABLE_INT_COLUMNS else merged[c].tolist() for c in cols
    ]
    return [list(row) for row in zip(*per_column)]


PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>OpenSkill Rating — {event_name}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root {{
    color-scheme: light dark;
    --fg: #1a1a1a;
    --bg: #ffffff;
    --muted: #666666;
    --border: #dddddd;
    --row-alt: #f7f7f8;
    --accent: #2b5fd9;
    --header-bg: #f0f1f3;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --fg: #e8e8e8;
      --bg: #16171a;
      --muted: #9a9a9a;
      --border: #33343a;
      --row-alt: #1d1e22;
      --accent: #6f9bff;
      --header-bg: #202226;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 1.5rem;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    color: var(--fg);
    background: var(--bg);
  }}
  h1 {{
    font-size: 1.3rem;
    margin: 0 0 0.15rem 0;
  }}
  .subtitle {{
    color: var(--muted);
    font-size: 0.85rem;
    margin-bottom: 1rem;
  }}
  .caveat {{
    font-size: 0.8rem;
    color: var(--muted);
    border-left: 3px solid var(--accent);
    padding: 0.4rem 0.7rem;
    margin-bottom: 1rem;
    max-width: 62rem;
  }}
  .controls {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    align-items: center;
    margin-bottom: 0.75rem;
  }}
  #search {{
    flex: 1 1 18rem;
    padding: 0.45rem 0.7rem;
    font-size: 0.95rem;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    color: var(--fg);
  }}
  select {{
    padding: 0.45rem 0.6rem;
    font-size: 0.9rem;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    color: var(--fg);
  }}
  #status {{
    font-size: 0.82rem;
    color: var(--muted);
    white-space: nowrap;
    margin-left: auto;
  }}
  .table-wrap {{
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 8px;
  }}
  table {{
    border-collapse: collapse;
    width: 100%;
    font-size: 0.88rem;
    min-width: 46rem;
  }}
  thead th {{
    position: sticky;
    top: 0;
    background: var(--header-bg);
    text-align: left;
    padding: 0.5rem 0.7rem;
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    border-bottom: 1px solid var(--border);
  }}
  thead th.num {{ text-align: right; }}
  thead th .arrow {{ color: var(--accent); margin-left: 0.25rem; }}
  tbody td {{
    padding: 0.4rem 0.7rem;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }}
  tbody td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  tbody tr:nth-child(even) {{ background: var(--row-alt); }}
  tbody tr:hover {{ background: color-mix(in srgb, var(--accent) 12%, var(--bg)); }}
  .pager {{
    display: flex;
    gap: 0.5rem;
    align-items: center;
    justify-content: flex-end;
    margin-top: 0.75rem;
    font-size: 0.85rem;
  }}
  .pager button {{
    padding: 0.3rem 0.7rem;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    color: var(--fg);
    cursor: pointer;
  }}
  .pager button:disabled {{
    opacity: 0.4;
    cursor: default;
  }}
  .empty {{
    padding: 1.5rem;
    text-align: center;
    color: var(--muted);
  }}
</style>
</head>
<body>
<h1>OpenSkill Rating — {event_name}</h1>
<div class="subtitle">{n_rows} rated competitors &middot; {n_rounds} rounds replayed &middot; {date_range}</div>
<div class="caveat">
  Phase 1 output: tie handling, cold-start prior, and tuning knobs are all
  library defaults, not yet validated against WCA's official ranking
  (that's Phase 2). Head-to-head format rounds are replayed using finishing
  position only, since WCA's export has no bracket/pairing data for them.
  <strong>Rating</strong> is OpenSkill's ordinal (mu &minus; 3&times;sigma),
  cold-started at mu={start_mu:g} (sigma/beta/tau at library defaults) — a
  display anchor only, not a modeling change (see <code>pipeline.py</code>).
  The rank column is WCA's own official rank for the event by average:
  <strong>WR</strong> (world) normally, switching to <strong>CR</strong>
  (continent) or <strong>NR</strong> (country/national) once you pick a
  continent or country below. Rows with no official average/single (e.g. no
  non-DNF result yet) show &ndash;.
</div>
<div class="controls">
  <input id="search" type="text" placeholder="Search by name or WCA ID&hellip;" autocomplete="off">
  <select id="continent-select"></select>
  <select id="country-select"></select>
  <span id="status"></span>
</div>
<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th data-col="0" class="num">Rank</th>
        <th data-col="1">WCA ID</th>
        <th data-col="2">Name</th>
        <th data-col="3">Country</th>
        <th data-col="5" class="num">Rating</th>
        <th data-col="rankmetric" id="rankmetric-header" class="num">WR</th>
        <th data-col="9" class="num">Single</th>
        <th data-col="10" class="num">Average</th>
        <th data-col="11" class="num">Rounds</th>
      </tr>
    </thead>
    <tbody id="tbody"></tbody>
  </table>
  <div id="empty" class="empty" style="display:none">No competitors match your search/filters.</div>
</div>
<div class="pager">
  <button id="prev">Prev</button>
  <span id="page-label"></span>
  <button id="next">Next</button>
</div>

<script id="rating-data" type="application/json">{data_json}</script>
<script>
(function () {{
  // Row layout: [rank, wca_id, name, country, continent, rating, wr, cr, nr, single_cs, average_cs, n_rounds]
  const NUMERIC = new Set([0, 5, 6, 7, 8, 9, 10, 11]);
  const WR = 6, CR = 7, NR = 8;
  const PAGE_SIZE = 50;

  const allRows = JSON.parse(document.getElementById('rating-data').textContent);
  let sortCol = 0;
  let sortDir = 1; // 1 = ascending
  let sortedRows = allRows.slice();
  let displayRows = sortedRows;
  let page = 1;

  const tbody = document.getElementById('tbody');
  const empty = document.getElementById('empty');
  const status = document.getElementById('status');
  const pageLabel = document.getElementById('page-label');
  const prevBtn = document.getElementById('prev');
  const nextBtn = document.getElementById('next');
  const searchInput = document.getElementById('search');
  const continentSelect = document.getElementById('continent-select');
  const countrySelect = document.getElementById('country-select');

  function escapeHtml(s) {{
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }}

  function formatTime(cs) {{
    if (cs === null) return '–';
    const minutes = Math.floor(cs / 6000);
    const seconds = (cs - minutes * 6000) / 100;
    return minutes > 0 ? `${{minutes}}:${{seconds.toFixed(2).padStart(5, '0')}}` : seconds.toFixed(2);
  }}

  // The rank-metric column shows WR (world), CR (continent), or NR
  // (country) depending on which scope is currently selected below.
  function rankMetricCol() {{
    return countrySelect.value ? NR : (continentSelect.value ? CR : WR);
  }}

  function rankMetricLabel() {{
    return countrySelect.value ? 'NR' : (continentSelect.value ? 'CR' : 'WR');
  }}

  function updateRankMetricHeader() {{
    const th = document.getElementById('rankmetric-header');
    const arrow = th.querySelector('.arrow');
    th.textContent = rankMetricLabel();
    if (arrow) th.appendChild(arrow);
  }}

  // --- Continent / country dropdowns, derived from the data itself ---
  const countriesByContinent = new Map();
  for (const r of allRows) {{
    const continent = r[4] || 'Unknown';
    const country = r[3] || 'Unknown';
    if (!countriesByContinent.has(continent)) countriesByContinent.set(continent, new Set());
    countriesByContinent.get(continent).add(country);
  }}
  const sortedContinents = [...countriesByContinent.keys()].sort();
  const allCountriesSorted = [...new Set(allRows.map(r => r[3] || 'Unknown'))].sort();

  function populateCountries(continent) {{
    const list = continent ? [...countriesByContinent.get(continent)].sort() : allCountriesSorted;
    const current = countrySelect.value;
    countrySelect.innerHTML = '<option value="">All countries</option>' +
      list.map(c => `<option value="${{escapeHtml(c)}}">${{escapeHtml(c)}}</option>`).join('');
    if (list.includes(current)) countrySelect.value = current;
  }}

  continentSelect.innerHTML = '<option value="">All continents</option>' +
    sortedContinents.map(c => `<option value="${{escapeHtml(c)}}">${{escapeHtml(c)}}</option>`).join('');
  populateCountries('');

  function onScopeChange() {{
    updateRankMetricHeader();
    if (sortCol === 'rankmetric') {{
      resort();
    }} else {{
      refilter();
    }}
  }}

  continentSelect.addEventListener('change', () => {{
    populateCountries(continentSelect.value);
    onScopeChange();
  }});
  countrySelect.addEventListener('change', onScopeChange);

  // --- Sort / filter / paginate ---
  function compareRows(a, b, col, dir) {{
    const rc = col === 'rankmetric' ? rankMetricCol() : col;
    const av = a[rc], bv = b[rc];
    if (NUMERIC.has(rc)) {{
      const an = av === null, bn = bv === null;
      if (an && bn) return 0;
      if (an) return 1;  // nulls (no time/rank yet) always sort last
      if (bn) return -1;
      return (av - bv) * dir;
    }}
    return String(av).localeCompare(String(bv), undefined, {{ sensitivity: 'base' }}) * dir;
  }}

  function resort() {{
    sortedRows = allRows.slice().sort((a, b) => compareRows(a, b, sortCol, sortDir));
    refilter();
  }}

  function refilter() {{
    const q = searchInput.value.trim().toLowerCase();
    const continent = continentSelect.value;
    const country = countrySelect.value;
    displayRows = sortedRows.filter(r => {{
      if (continent && r[4] !== continent) return false;
      if (country && r[3] !== country) return false;
      if (q && !(String(r[2]).toLowerCase().includes(q) || String(r[1]).toLowerCase().includes(q))) return false;
      return true;
    }});
    page = 1;
    render();
  }}

  function render() {{
    const totalPages = Math.max(1, Math.ceil(displayRows.length / PAGE_SIZE));
    page = Math.min(Math.max(1, page), totalPages);
    const start = (page - 1) * PAGE_SIZE;
    const slice = displayRows.slice(start, start + PAGE_SIZE);

    if (slice.length === 0) {{
      tbody.innerHTML = '';
      empty.style.display = 'block';
    }} else {{
      empty.style.display = 'none';
      tbody.innerHTML = slice.map(r => `<tr>
        <td class="num">${{r[0]}}</td>
        <td>${{escapeHtml(r[1])}}</td>
        <td>${{escapeHtml(r[2])}}</td>
        <td>${{escapeHtml(r[3])}}</td>
        <td class="num">${{r[5].toFixed(2)}}</td>
        <td class="num">${{r[rankMetricCol()] === null ? '–' : r[rankMetricCol()]}}</td>
        <td class="num">${{formatTime(r[9])}}</td>
        <td class="num">${{formatTime(r[10])}}</td>
        <td class="num">${{r[11]}}</td>
      </tr>`).join('');
    }}

    status.textContent = `${{displayRows.length.toLocaleString()}} of ${{allRows.length.toLocaleString()}} competitors`;
    pageLabel.textContent = `Page ${{page}} of ${{totalPages}}`;
    prevBtn.disabled = page <= 1;
    nextBtn.disabled = page >= totalPages;

    document.querySelectorAll('thead th[data-col]').forEach(th => {{
      const col = th.dataset.col === 'rankmetric' ? 'rankmetric' : Number(th.dataset.col);
      const existing = th.querySelector('.arrow');
      if (existing) existing.remove();
      if (col === sortCol) {{
        const span = document.createElement('span');
        span.className = 'arrow';
        span.textContent = sortDir === 1 ? '↑' : '↓';
        th.appendChild(span);
      }}
    }});
  }}

  document.querySelectorAll('thead th[data-col]').forEach(th => {{
    th.addEventListener('click', () => {{
      const col = th.dataset.col === 'rankmetric' ? 'rankmetric' : Number(th.dataset.col);
      if (col === sortCol) {{
        sortDir *= -1;
      }} else {{
        sortCol = col;
        sortDir = 1;
      }}
      resort();
    }});
  }});

  let debounceHandle;
  searchInput.addEventListener('input', () => {{
    clearTimeout(debounceHandle);
    debounceHandle = setTimeout(refilter, 120);
  }});

  prevBtn.addEventListener('click', () => {{ page -= 1; render(); }});
  nextBtn.addEventListener('click', () => {{ page += 1; render(); }});

  render();
}})();
</script>
</body>
</html>
"""


def generate_html_report(
    ratings: pd.DataFrame,
    persons: pd.DataFrame,
    country_continent: pd.DataFrame,
    ranks_average: pd.DataFrame,
    ranks_single: pd.DataFrame,
    event_name: str,
    out_path: Path,
    n_rounds: int | None = None,
    date_range: str = "",
    start_mu: float = DEFAULT_START_MU,
) -> None:
    rows = build_rows(ratings, persons, country_continent, ranks_average, ranks_single)
    data_json = json.dumps(rows, separators=(",", ":")).replace("</", "<\\/")

    html = PAGE_TEMPLATE.format(
        event_name=event_name,
        n_rows=f"{len(rows):,}",
        n_rounds=f"{n_rounds:,} rounds replayed" if n_rounds is not None else "",
        date_range=date_range,
        start_mu=start_mu,
        data_json=data_json,
    )
    out_path.write_text(html, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True, help="WCA event id, e.g. 333")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--ratings-csv", type=Path, default=None, help="Defaults to analysis/output/<event>_ratings.csv"
    )
    parser.add_argument("--out", type=Path, default=None, help="Defaults to analysis/output/<event>_ratings.html")
    parser.add_argument(
        "--start-mu",
        type=float,
        default=DEFAULT_START_MU,
        help="Cold-start mu the ratings CSV was generated with (display only — must match the pipeline.py run)",
    )
    args = parser.parse_args()

    ratings_csv = args.ratings_csv or DEFAULT_OUTPUT_DIR / f"{args.event}_ratings.csv"
    out = args.out or DEFAULT_OUTPUT_DIR / f"{args.event}_ratings.html"

    ratings = pd.read_csv(ratings_csv)
    persons = load_latest_persons(args.data_dir)
    event_name = load_event_name(args.data_dir, args.event)
    country_continent = load_country_continent(args.data_dir)
    ranks_average = load_ranks(args.data_dir, args.event, "average")
    ranks_single = load_ranks(args.data_dir, args.event, "single")

    results = load_results(args.data_dir, event_ids=[args.event])
    competitions = load_competitions(args.data_dir)
    round_types = load_round_types(args.data_dir)
    ordered = build_ordered_rounds(results, competitions, round_types)
    n_rounds = len(ordered.groupby(["competition_id", "round_type_id"], observed=True))
    first, last = ordered.iloc[0], ordered.iloc[-1]
    date_range = (
        f"{int(first['year'])}-{int(first['month']):02d}-{int(first['day']):02d} "
        f"to {int(last['year'])}-{int(last['month']):02d}-{int(last['day']):02d}"
    )

    generate_html_report(
        ratings,
        persons,
        country_continent,
        ranks_average,
        ranks_single,
        event_name,
        out,
        n_rounds=n_rounds,
        date_range=date_range,
        start_mu=args.start_mu,
    )
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
