"""Output formats for contribution reports."""

from __future__ import annotations

import json

from .models import Report


def render_json(report: Report, *, pretty: bool = True) -> str:
    """Render a stable UTF-8-friendly JSON document."""
    options = {"ensure_ascii": False, "sort_keys": True}
    if pretty:
        options["indent"] = 2
    else:
        options["separators"] = (",", ":")
    return json.dumps(report.to_dict(), **options)
