"""A small, dependency-free client for GitHub's REST API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from collections.abc import Iterator
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import __version__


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
        value = next((value for key, value in self.headers.items() if key.lower() == "x-ratelimit-remaining"), None)
        return int(value) if value and value.isascii() and value.isdecimal() else None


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
            "User-Agent": f"gh-contribution-insights/{__version__}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        request = Request(url, headers=headers, method="GET")
        if self.token:
            # urllib does not copy unredirected headers into redirected requests.
            request.add_unredirected_header("Authorization", f"Bearer {self.token}")
        try:
            with urlopen(request, timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))
                return APIResponse(payload, response.status, dict(response.headers.items()))
        except HTTPError as error:
            response_headers = {key.lower(): value for key, value in (error.headers or {}).items()}
            if error.code == 429 or (error.code == 403 and (
                response_headers.get("x-ratelimit-remaining") == "0" or "retry-after" in response_headers
            )):
                detail = "GitHub API rate limit reached."
                retry_after = response_headers.get("retry-after", "")
                reset = response_headers.get("x-ratelimit-reset", "")
                if retry_after.isascii() and retry_after.isdecimal():
                    detail += f" Retry after {retry_after} seconds."
                elif reset.isascii() and reset.isdecimal() and len(reset) <= 10:
                    reset_at = datetime.fromtimestamp(int(reset), timezone.utc)
                    detail += f" Limit resets at {reset_at.isoformat()}."
                raise GitHubAPIError(detail, status=error.code) from error
            try:
                detail = json.loads(error.read().decode("utf-8")).get("message", str(error))
            except (ValueError, AttributeError):
                detail = str(error)
            raise GitHubAPIError(detail, status=error.code) from error
        except URLError as error:
            raise GitHubAPIError(f"Unable to reach GitHub: {error.reason}") from error
        except TimeoutError as error:
            raise GitHubAPIError("GitHub request timed out.") from error
        except ValueError as error:
            raise GitHubAPIError("GitHub returned an invalid JSON response.") from error

    def paginate(self, path: str, params: Mapping[str, object] | None = None, *, limit: int = 300) -> Iterator[Any]:
        """Yield at most ``limit`` items from a page-numbered list endpoint."""
        if limit < 0:
            raise ValueError("limit must be non-negative")
        base_params = dict(params or {})
        page = 1
        yielded = 0
        page_size = min(100, limit)
        while yielded < limit:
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
