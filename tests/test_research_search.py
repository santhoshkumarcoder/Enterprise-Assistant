from app.research.models import SearchHit
from app.research.search import FakeSearchClient, SearXNGSearchClient


def test_fake_search_client_matches_keyword_case_insensitively():
    hits = {"enterprise ai": [SearchHit(title="A", url="https://a.example/1"),
                               SearchHit(title="B", url="https://a.example/2")]}
    client = FakeSearchClient(hits)
    assert [h.title for h in client.search("Trends in Enterprise AI", k=5)] == ["A", "B"]


def test_fake_search_client_respects_k():
    hits = {"ai": [SearchHit(title="A", url="https://a.example/1"),
                   SearchHit(title="B", url="https://a.example/2")]}
    client = FakeSearchClient(hits)
    assert len(client.search("ai", k=1)) == 1


def test_fake_search_client_returns_nothing_for_unknown_query():
    client = FakeSearchClient({"ai": [SearchHit(title="A", url="https://a.example/1")]})
    assert client.search("unrelated topic", k=5) == []


def test_searxng_client_parses_results_and_extracts_publisher(monkeypatch):
    payload = {"results": [
        {"title": "Enterprise AI in 2026", "url": "https://news.example.com/article",
         "content": "A summary snippet.", "publishedDate": "2026-01-15"},
        {"title": "", "url": "https://other.example.org/x", "content": "No title given."},
    ]}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    captured = {}

    def fake_get(url, params=None, timeout=None):
        captured["url"] = url
        captured["params"] = params
        return FakeResponse()

    monkeypatch.setattr("requests.get", fake_get)
    client = SearXNGSearchClient("http://localhost:8080/")
    hits = client.search("enterprise ai", k=5)

    assert captured["url"] == "http://localhost:8080/search"
    assert captured["params"] == {"q": "enterprise ai", "format": "json"}
    assert hits[0].title == "Enterprise AI in 2026"
    assert hits[0].publisher == "news.example.com"
    assert hits[0].published_date == "2026-01-15"
    assert hits[1].title == "https://other.example.org/x"  # falls back to the URL


def test_searxng_client_respects_k(monkeypatch):
    payload = {"results": [{"title": f"t{i}", "url": f"https://a.example/{i}"}
                            for i in range(5)]}
    monkeypatch.setattr("requests.get", lambda *a, **k: type(
        "R", (), {"raise_for_status": lambda self: None, "json": lambda self: payload})())
    client = SearXNGSearchClient("http://localhost:8080")
    assert len(client.search("q", k=2)) == 2
