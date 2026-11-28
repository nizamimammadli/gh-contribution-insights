# Public repository health snapshot

```console
gh-insights octocat/Hello-World --repository --sample-limit 30 --output health.json
```

Repository mode emits JSON with a schema version and the requested sample
limit. It uses three anonymous REST requests even if `GITHUB_TOKEN` is set.
Its sample size defaults to 30 and can range from 1 to 100.

- **Repository:** Archive and disabled status, latest push timestamp, stars,
  and forks. A missing API field is represented by `null`.
- **Releases:** Counts within the first page returned by GitHub and the newest
  publication dates observed in that page, including a separate stable date.
  Drafts and records without a usable publication date are excluded from
  publication counts. The sample can omit older releases.
- **Actions:** Completed workflow conclusions and median approximate elapsed
  time, computed from the run's start and last-update timestamps. This is a
  wall-clock approximation, not billable runner time or the sum of job
  durations. The report shows the number of usable duration samples.

Both publication dates and median duration can be `null` when the sample lacks
usable records. API errors fail the snapshot rather than converting unavailable
activity into zero metrics. Use the reported counts alongside the configured
limit when comparing repositories or repeat observations.
