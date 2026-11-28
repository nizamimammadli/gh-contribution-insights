# Compare saved contribution reports

Save a JSON report now, then run the same command with a new filename on a later
date. Use the same fork setting each time.

```console
gh-insights octocat --snapshot -o baseline.json
gh-insights octocat --snapshot -o current.json
gh-insights-compare baseline.json current.json
```

The comparison runs offline and accepts reports from v0.2.0. Positive and negative
values show the difference between the two snapshots. Added and removed entries
describe report membership. A rename, settings change, or repository collection
limit can change membership. GitHub search index changes can affect activity totals.

Profile snapshots use schema version 1, report type `public-profile`, and an
ISO 8601 UTC capture time. They include the fork setting and the same profile,
activity, and repository fields as ordinary JSON. Comparing two versioned
snapshots checks the fork setting and capture order and returns the period.
Ordinary `--format json` output and comparisons of legacy files remain supported.

Pass three or more versioned files to see the changes between adjacent captures.
Use `--since` or `--until` to select captures by their UTC dates, inclusive. Dates
select saved observations, so deltas still cover the actual capture times.

```console
gh-insights-compare jan.json feb.json mar.json apr.json --since 2026-02-01 --until 2026-04-30
```

Trend mode sorts snapshots by capture time and needs at least two distinct
captures of the same login with the same fork settings. Its JSON uses
`report_type: public-profile-trend` and `schema_version: 1`. Each item in
`periods` contains its capture boundaries and signed counter changes.
