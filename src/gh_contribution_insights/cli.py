"""Command-line interface for gh-contribution-insights."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .client import GitHubAPIError
from .renderers import render_json, render_markdown
from .report import build_report


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(prog="gh-insights", description="Report a GitHub user's public contribution activity.")
    value.add_argument("login", help="GitHub login to inspect")
    value.add_argument("--format", choices=("json", "markdown"), default="markdown")
    value.add_argument("--compact", action="store_true", help="emit compact JSON (JSON format only)")
    value.add_argument("--include-forks", action="store_true", help="include forked repositories")
    return value


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        report = build_report(args.login, include_forks=args.include_forks)
    except (GitHubAPIError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    output = render_json(report, pretty=not args.compact) if args.format == "json" else render_markdown(report)
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
