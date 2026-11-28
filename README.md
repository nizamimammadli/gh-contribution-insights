# gh-contribution-insights

A dependency-free Python CLI and library that summarizes a GitHub user's public
profile, owned repositories, issues, and merged pull requests. Use HTML for
sharing, CSV for spreadsheet analysis, Markdown for notes, or JSON for scripts.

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

Save a browser report or export one row per repository to a spreadsheet:

```console
gh-insights octocat --format html --output report.html
gh-insights octocat --format csv --output repositories.csv
```

Open `report.html` in a browser. It renders offline and contains profile totals,
activity totals, and a repository table. The CSV includes repository name, URL,
stars, forks, and fork status. Text that could be interpreted as a spreadsheet
formula is prefixed with an apostrophe. Use JSON if you need exact raw values or
account-level totals. Output files use UTF-8 and must be new paths.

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
