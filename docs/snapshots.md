# Compare saved contribution reports

Save a JSON report now, then run the same command with a new filename on a later
date. Use the same fork setting each time.

```console
gh-insights octocat --format json -o baseline.json
gh-insights octocat --format json -o current.json
gh-insights-compare baseline.json current.json
```

The comparison runs offline and accepts reports from v0.2.0. Positive and negative
values show the difference between the two snapshots. Added and removed entries
describe report membership. A rename, settings change, or repository collection
limit can change membership. GitHub search index changes can affect activity totals.
