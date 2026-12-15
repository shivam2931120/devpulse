import json
import os
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from time import monotonic

import requests

from .fixtures_data import TOPICS
from .models import Provider

PAGE_LIMIT = 30
MAX_BYTES = 4 * 1024 * 1024


class FetchError(Exception):
    def __init__(self, reason, retry_at=None):
        super().__init__(reason)
        self.retry_at = retry_at


def retry_deadline(headers, backoff=None):
    now = datetime.now(UTC)
    try:
        if backoff is not None:
            return now + timedelta(seconds=int(backoff))
        retry_after = headers.get("Retry-After")
        if retry_after:
            if retry_after.isdecimal():
                return now + timedelta(seconds=int(retry_after))
            deadline = parsedate_to_datetime(retry_after)
            if deadline.utcoffset() is not None:
                return deadline
        if headers.get("X-RateLimit-Reset"):
            return datetime.fromtimestamp(int(headers["X-RateLimit-Reset"]), UTC)
    except (TypeError, ValueError, OverflowError, OSError):
        pass
    return now + timedelta(hours=4)


def get_json(url, params, headers=None):
    started = monotonic()
    try:
        with requests.get(url, params=params, headers=headers, timeout=(4, 10),
                          allow_redirects=False, stream=True) as response:
            if response.status_code != 200:
                if (response.status_code in {429, 502} or "Retry-After" in response.headers
                        or response.status_code == 403 and "X-RateLimit-Remaining" in response.headers):
                    raise FetchError("provider throttle", retry_deadline(response.headers))
                raise FetchError("unexpected HTTP status")
            body = bytearray()
            for chunk in response.iter_content(16384):
                body.extend(chunk)
                if len(body) > MAX_BYTES or monotonic() - started > 20:
                    raise FetchError("response limit")
            return json.loads(body), response.headers
    except requests.Timeout:
        raise FetchError("timeout") from None
    except requests.RequestException:
        raise FetchError("network error") from None
    except (UnicodeError, ValueError):
        raise FetchError("invalid JSON") from None


def github(repo):
    endpoint = f"https://api.github.com/repos/{repo}/issues"
    headers = {"Accept": "application/vnd.github+json"}
    token = os.getenv("GITHUB_SOURCE_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload, metadata = get_json(endpoint, {
        "state": "all", "sort": "created", "direction": "desc", "per_page": PAGE_LIMIT,
    }, headers)
    retry_at = None
    if metadata.get("X-RateLimit-Remaining") == "0" or "Retry-After" in metadata:
        retry_at = retry_deadline(metadata)
    return endpoint, payload, 'rel="next"' in metadata.get("Link", ""), retry_at


def stack(tag):
    endpoint = "https://api.stackexchange.com/2.3/questions"
    payload, headers = get_json(endpoint, {
        "tagged": tag, "site": "stackoverflow", "sort": "creation", "order": "desc", "pagesize": PAGE_LIMIT,
    })
    metadata = payload if isinstance(payload, dict) else {}
    retry_at = None
    if metadata.get("quota_remaining") == 0:
        retry_at = datetime.now(UTC) + timedelta(days=1)
    if metadata.get("backoff") or "Retry-After" in headers:
        deadline = retry_deadline(headers, metadata.get("backoff"))
        retry_at = max(retry_at, deadline) if retry_at else deadline
    return endpoint, payload, bool(metadata.get("has_more")), retry_at


def dev(tag):
    endpoint = "https://dev.to/api/articles"
    payload, headers = get_json(endpoint, {"tag": tag, "per_page": PAGE_LIMIT},
                          {"Accept": "application/vnd.forem.api-v1+json"})
    retry_at = retry_deadline(headers) if "Retry-After" in headers else None
    return endpoint, payload, isinstance(payload, list) and len(payload) >= PAGE_LIMIT, retry_at


def fetch(provider, topic):
    repo = TOPICS[topic]
    if provider == Provider.GITHUB:
        return github(repo)
    if provider == Provider.STACK:
        return stack(topic)
    return dev(topic)
