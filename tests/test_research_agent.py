from app.agents.research import FakeResearchSummarizer, build_research_agent
from app.config import Settings
from app.models import AgentInput, UserContext
from app.research.models import SearchHit
from app.research.search import FakeSearchClient

HIT = SearchHit(title="Enterprise AI trends 2026", url="https://example.com/a",
                 snippet="Enterprise AI adoption rose sharply in 2026.",
                 publisher="example.com", published_date="2026-01-01")


def task(question, task_id="t1"):
    return AgentInput(execution_id="e1", task_id=task_id,
                       user_context=UserContext(user_id="u1"),
                       user_request=question, task_description=question)


def make_agent(hits=None, summarizer=None):
    search = FakeSearchClient({"enterprise ai": hits or [HIT]})
    return build_research_agent(search=search, summarizer=summarizer or FakeResearchSummarizer(),
                                 settings=Settings())


def test_success_returns_summary_and_sources():
    agent = make_agent()
    result = agent(task("current trends in enterprise ai"))
    assert result.status == "success"
    assert "[src1]" in result.summary
    assert result.sources and result.sources[0].reference == "https://example.com/a"


def test_no_matching_results_is_reported_as_no_evidence():
    agent = make_agent()
    result = agent(task("something totally unrelated"))
    assert result.status == "no_evidence"
    assert not result.sources


def test_search_failure_is_reported_not_fabricated():
    class BrokenSearch:
        def search(self, query, k):
            raise RuntimeError("network down")

    agent = build_research_agent(search=BrokenSearch(), summarizer=FakeResearchSummarizer(),
                                  settings=Settings())
    result = agent(task("anything"))
    assert result.status == "failed"
    assert result.error.code == "search_failed"


def test_summarizer_failure_still_returns_sources():
    class BrokenSummarizer:
        def summarize(self, question, evidence):
            raise RuntimeError("model unavailable")

    agent = make_agent(summarizer=BrokenSummarizer())
    result = agent(task("current trends in enterprise ai"))
    assert result.status == "partial"
    assert result.sources
