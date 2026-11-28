"""Output formats for contribution reports."""

from __future__ import annotations

import csv
from html import escape
from io import StringIO
import json
from urllib.parse import urlsplit

from .models import Report


def _report_totals(report: Report) -> tuple[tuple[str, int], ...]:
    return (
        ("Public repositories", report.profile.public_repos),
        ("Followers", report.profile.followers),
        ("Public merged pull requests", report.activity.merged_pull_requests),
        ("Public issues opened", report.activity.opened_issues),
        ("Public issues closed", report.activity.closed_issues),
    )


def render_json(report: Report, *, pretty: bool = True) -> str:
    """Render a stable UTF-8-friendly JSON document."""
    options = {"ensure_ascii": False, "sort_keys": True}
    if pretty:
        options["indent"] = 2
    else:
        options["separators"] = (",", ":")
    return json.dumps(report.to_dict(), **options)


def render_markdown(report: Report) -> str:
    """Render a human-readable Markdown summary."""
    profile = report.profile
    lines = [
        f"# GitHub contribution report: {profile.login}", "",
        f"Profile: [{profile.name or profile.login}]({profile.url})", "",
        *(f"- {label}: {value}" for label, value in _report_totals(report)), "",
        "## Owned repositories", "",
    ]
    if not report.repositories:
        lines.append("No owned public repositories found.")
    else:
        lines.extend(["| Repository | Stars | Forks |", "|---|---:|---:|"])
        for repo in report.repositories:
            safe_name = repo.name.replace("|", "\\|")
            lines.append(f"| [{safe_name}]({repo.url}) | {repo.stars} | {repo.forks} |")
    return "\n".join(lines) + "\n"


def _spreadsheet_text(value: str) -> str:
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def render_csv(report: Report) -> str:
    """Export one row per repository for spreadsheet analysis."""
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n", quoting=csv.QUOTE_ALL)
    writer.writerow(("repository", "url", "stars", "forks", "is_fork"))
    for repo in report.repositories:
        writer.writerow((_spreadsheet_text(repo.name), _spreadsheet_text(repo.url),
                         repo.stars, repo.forks, str(repo.is_fork).lower()))
    return buffer.getvalue()


def _html_link(label: str, url: str) -> str:
    label = escape(label)
    try:
        parts = urlsplit(url)
    except ValueError:
        return label
    if parts.scheme != "https" or parts.netloc.lower() != "github.com":
        return label
    return f'<a href="{escape(url, quote=True)}">{label}</a>'


def render_html(report: Report) -> str:
    """Render a self-contained, offline-readable HTML report."""
    profile = report.profile
    title = f"GitHub contribution report for {escape(profile.login)}"
    totals = "\n".join(f"<dt>{label}</dt><dd>{value}</dd>" for label, value in _report_totals(report))
    rows = "\n".join(
        f"<tr><th scope=\"row\">{_html_link(repo.name, repo.url)}</th>"
        f"<td>{repo.stars:d}</td><td>{repo.forks:d}</td><td>{'Yes' if repo.is_fork else 'No'}</td></tr>"
        for repo in report.repositories
    )
    repositories = (
        '<div class="scroll"><table id="repositories"><caption>Public repositories in this report</caption>'
        '<thead><tr><th scope="col">Repository</th><th scope="col">Stars</th>'
        '<th scope="col">Forks</th><th scope="col">Is a fork</th></tr></thead>'
        f"<tbody>{rows}</tbody></table></div>" if rows else "<p>No repositories in this report.</p>"
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 1rem/1.55 system-ui, sans-serif; margin: 2rem auto; max-width: 68ch; padding: 0 1rem; }}
dt {{ font-weight: 600; }}
dd {{ margin: 0 0 .6rem; }}
table {{ border-collapse: collapse; width: 100%; overflow-wrap: anywhere; }}
th, td {{ border-bottom: 1px solid GrayText; padding: .5rem; text-align: left; }}
caption {{ text-align: left; padding-block: .5rem; }}
.scroll {{ overflow-x: auto; }}
input {{ font: inherit; max-width: 100%; }}
</style>
</head>
<body><main>
<h1>{title}</h1>
<p>{_html_link(profile.name or profile.login, profile.url)}</p>
<h2>Activity and profile</h2>
<dl>{totals}</dl>
<h2>Owned repositories</h2>
<div id="repo-filter" hidden>
<label for="repo-query">Filter repositories by name</label>
<input id="repo-query" type="search" aria-controls="repositories">
<p id="repo-count" role="status"></p>
</div>
{repositories}
</main>
<script>
const table = document.getElementById("repositories");
if (table) {{
  const query = document.getElementById("repo-query");
  const count = document.getElementById("repo-count");
  const rows = Array.from(table.tBodies[0].rows);
  const update = () => {{
    const term = query.value.trim().toLowerCase();
    let visible = 0;
    for (const row of rows) {{
      row.hidden = !row.cells[0].textContent.toLowerCase().includes(term);
      if (!row.hidden) visible++;
    }}
    count.textContent = visible + " of " + rows.length + " repositories shown";
  }};
  query.addEventListener("input", update);
  document.getElementById("repo-filter").hidden = false;
  update();
}}
</script>
</body>
</html>
"""
