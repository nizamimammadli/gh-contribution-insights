# gh-contribution-insights

A dependency-free Python CLI and library that summarizes a GitHub user's public
profile, owned repositories, issues, and merged pull requests. Reports can be
readable Markdown or stable JSON for scripts.

## Install

Python 3.10 or newer is required.

```console
python -m pip install git+https://github.com/nizamimammadli/gh-contribution-insights.git
```

## Use

Create a Markdown report:

```console
gh-insights octocat
```

Produce compact JSON or include forks:

```console
gh-insights octocat --format json --compact
gh-insights octocat --include-forks
```

Use the library in another Python program:

```python
from gh_contribution_insights.report import build_report
from gh_contribution_insights.renderers import render_json

print(render_json(build_report("octocat")))
```

The CLI works anonymously for small reports. Set `GITHUB_TOKEN` to increase the
API rate limit. The token needs no write permissions because the program only
performs `GET` requests. It is read from the environment and never included in
output.

## What the numbers mean

Only public GitHub data is reported. Search totals can differ from contribution
calendar totals, particularly when private activity or GitHub's search indexing
delay is involved. Generic milestone calculations are configurable and should
not be interpreted as GitHub's official achievement rules.

## Test

```console
python -m pip install .
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) before proposing a change.

## License

MIT
