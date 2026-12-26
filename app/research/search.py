"""Search tool access (spec 6.5). SearXNGSearchClient calls a self-hosted SearXNG
instance's JSON API -- the only approved search tool, never a public third-party API
chosen at runtime. FakeSearchClient is a deterministic offline stand-in for tests and the
offline demo."""
from typing import Protocol
from urllib.parse import urlparse

from .models import SearchHit


class SearchClient(Protocol):
    def search(self, query: str, k: int) -> list[SearchHit]: ...


class SearXNGSearchClient:
    def __init__(self, base_url: str, timeout_seconds: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def search(self, query: str, k: int) -> list[SearchHit]:
        import requests

        resp = requests.get(f"{self.base_url}/search",
                             params={"q": query, "format": "json"},
                             timeout=self.timeout_seconds)
        resp.raise_for_status()
        payload = resp.json()
        hits = []
        for item in payload.get("results", [])[:k]:
            url = item.get("url", "")
            if not url:
                continue
            hits.append(SearchHit(title=item.get("title") or url, url=url,
                                   snippet=item.get("content", ""),
                                   publisher=urlparse(url).netloc,
                                   published_date=item.get("publishedDate")))
        return hits


class FakeSearchClient:
    """Offline stand-in: returns fixed results when the query contains a configured
    keyword, and nothing otherwise. Not a real search engine."""

    def __init__(self, hits: dict[str, list[SearchHit]] | None = None):
        self.hits = hits or {}

    def search(self, query: str, k: int) -> list[SearchHit]:
        text = query.lower()
        for keyword, results in self.hits.items():
            if keyword.lower() in text:
                return results[:k]
        return []
