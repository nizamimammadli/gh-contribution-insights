"""A small, dependency-free client for GitHub's REST API."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from collections.abc import Iterator
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class GitHubAPIError(RuntimeError):
    """Raised when GitHub returns an error or cannot be reached."""

    def __init__(self, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class APIResponse:
    """Decoded API data with the response metadata callers commonly need."""

    data: Any
    status: int
    headers: Mapping[str, str]

    @property
    def remaining_requests(self) -> int | None:
        value = self.headers.get("x-ratelimit-remaining")
        return int(value) if value and value.isdigit() else None


class GitHubClient:
    """Read-only GitHub REST client using Python's standard library."""

    def __init__(self, token: str | None = None, *, base_url: str = "https://api.github.com") -> None:
        self.token = token if token is not None else os.getenv("GITHUB_TOKEN")
        self.base_url = base_url.rstrip("/")

    def get(self, path: str, params: Mapping[str, object] | None = None) -> APIResponse:
        query = urlencode(params or {})
        url = f"{self.base_url}/{path.lstrip('/')}"
        if query:
            url = f"{url}?{query}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "gh-contribution-insights/0.1",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(url, headers=headers, method="GET")
        try:
            with urlopen(request, timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))
                return APIResponse(payload, response.status, dict(response.headers.items()))
        except HTTPError as error:
            try:
                detail = json.loads(error.read().decode("utf-8")).get("message", str(error))
            except (ValueError, AttributeError):
                detail = str(error)
            raise GitHubAPIError(detail, status=error.code) from error
        except URLError as error:
            raise GitHubAPIError(f"Unable to reach GitHub: {error.reason}") from error

    def paginate(self, path: str, params: Mapping[str, object] | None = None, *, limit: int = 300) -> Iterator[Any]:
        """Yield list items across pages, never requesting more than ``limit``."""
        if limit < 0:
            raise ValueError("limit must be non-negative")
        base_params = dict(params or {})
        page = 1
        yielded = 0
        while yielded < limit:
            page_size = min(100, limit - yielded)
            response = self.get(path, {**base_params, "per_page": page_size, "page": page})
            if not isinstance(response.data, list):
                raise GitHubAPIError("Expected a list response while paginating")
            if not response.data:
                break
            for item in response.data:
                yield item
                yielded += 1
                if yielded == limit:
                    return
            if len(response.data) < page_size:
                break
            page += 1
