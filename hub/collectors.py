import json
import os
from time import monotonic

import requests

from .fixtures_data import TOPICS
from .models import Provider

PAGE_LIMIT = 30
MAX_BYTES = 4 * 1024 * 1024


class FetchError(Exception):
    def __init__(self, reason, pause=False):
        super().__init__(reason)
        self.pause = pause


def get_json(url, params, headers=None):
    started = monotonic()
    try:
        with requests.get(url, params=params, headers=headers, timeout=(4, 10),
                          allow_redirects=False, stream=True) as response:
            if (response.status_code in {429, 502} or "Retry-After" in response.headers
                    or response.status_code == 403 and "X-RateLimit-Remaining" in response.headers):
                raise FetchError("provider throttle", pause=True)
            if response.status_code != 200:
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
    return endpoint, payload, 'rel="next"' in metadata.get("Link", ""), metadata.get("X-RateLimit-Remaining") == "0"


def stack(tag):
    endpoint = "https://api.stackexchange.com/2.3/questions"
    payload, _ = get_json(endpoint, {
        "tagged": tag, "site": "stackoverflow", "sort": "creation", "order": "desc", "pagesize": PAGE_LIMIT,
    })
    metadata = payload if isinstance(payload, dict) else {}
    paused = bool(metadata.get("backoff") or metadata.get("quota_remaining") == 0)
    return endpoint, payload, bool(metadata.get("has_more")), paused


def dev(tag):
    endpoint = "https://dev.to/api/articles"
    payload, _ = get_json(endpoint, {"tag": tag, "per_page": PAGE_LIMIT},
                          {"Accept": "application/vnd.forem.api-v1+json"})
    return endpoint, payload, isinstance(payload, list) and len(payload) >= PAGE_LIMIT, False


def fetch(provider, topic):
    repo = TOPICS[topic]
    if provider == Provider.GITHUB:
        return github(repo)
    if provider == Provider.STACK:
        return stack(topic)
    return dev(topic)
