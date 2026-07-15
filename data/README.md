# Data

Drop the WCA public export here (e.g. `WCA_export_v2_XXX_YYYYMMDDTHHMMSSZ.tsv/`),
downloaded from https://www.worldcubeassociation.org/export/results — same source the
sibling `WCA-Rating-System-Design` project uses.

Tables/columns this project will need (mirrors the sibling project's usage):

| File | Key columns |
|------|-------------|
| `WCA_export_results.tsv` | `id`, `pos`, `best`, `average`, `competition_id`, `round_type_id`, `event_id`, `person_id`, `format_id` |
| `WCA_export_competitions.tsv` | `id`, `year`, `month`, `day`, `country_id` |
| `WCA_export_persons.tsv` | `wca_id`, `name`, `country_id` |
| `WCA_export_events.tsv` | `id`, `format` (time/number/multi) |

Note: unlike the sibling project, `result_attempts.tsv` (individual solve times) is
**not** needed here — this project rates on `pos` (finishing rank) only, never on the
raw time values.
