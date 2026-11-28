"""Command-line interface for gh-contribution-insights."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from .client import GitHubAPIError
from .renderers import render_csv, render_html, render_json, render_markdown
from .report import build_report
from .repository_health import build_repository_health


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(prog="gh-insights", description="Report a GitHub user's public contribution activity.")
    value.add_argument("login", help="GitHub login or OWNER/REPO with --repository")
    value.add_argument("--repository", action="store_true", help="generate a public repository health snapshot")
    value.add_argument("--sample-limit", type=int, help="maximum releases and Actions runs to sample (default: 30)")
    value.add_argument("--format", choices=("json", "markdown", "html", "csv"))
    value.add_argument("--snapshot", action="store_true", help="emit versioned profile JSON with capture time and settings")
    value.add_argument("-o", "--output", type=Path, help="write UTF-8 to a new file instead of stdout")
    value.add_argument("--compact", action="store_true", help="emit compact JSON (JSON format only)")
    value.add_argument("--include-forks", action="store_true", help="include forked repositories")
    return value


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.snapshot and (args.repository or args.format not in (None, "json")):
            raise ValueError("--snapshot requires profile JSON output.")
        if args.repository:
            if args.format not in (None, "json") or args.include_forks:
                raise ValueError("Repository mode supports JSON and does not use --include-forks.")
            sample_limit = 30 if args.sample_limit is None else args.sample_limit
            health = build_repository_health(args.login, limit=sample_limit)
            output = json.dumps(health, separators=(",", ":") if args.compact else None,
                                indent=None if args.compact else 2, sort_keys=True) + "\n"
        else:
            if args.sample_limit is not None:
                raise ValueError("--sample-limit requires --repository.")
            report = build_report(args.login, include_forks=args.include_forks)
            if args.snapshot:
                payload = {
                    **report.to_dict(),
                    "schema_version": 1,
                    "report_type": "public-profile",
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "settings": {"include_forks": args.include_forks},
                }
                output = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                    indent=None if args.compact else 2,
                                    separators=(",", ":") if args.compact else None) + "\n"
            elif args.format == "json":
                output = render_json(report, pretty=not args.compact)
            else:
                renderer = {"markdown": render_markdown, "html": render_html, "csv": render_csv}
                output = renderer[args.format or "markdown"](report)
        if args.output is None:
            print(output, end="")
        else:
            with args.output.open("x", encoding="utf-8", newline="") as destination:
                destination.write(output)
    except (GitHubAPIError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
