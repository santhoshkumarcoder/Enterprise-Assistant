"""Builds the agent dict used by the Assistant: real agents where wired up, mock
placeholders otherwise. "rag" and "sql" need their database configured; "research" needs
a SearXNG endpoint configured; "coding" needs no infrastructure, so it is always real."""
from ..config import Settings
from ..documents.embeddings import FakeEmbeddings, OpenAIEmbeddings
from ..documents.store import PGVectorStore
from ..research.search import FakeSearchClient, SearXNGSearchClient
from ..sql.drafter import FakeSqlDrafter, OpenAISqlDrafter
from ..sql.executor import PostgresSqlExecutor
from .coding import FakeCodingAssistant, OpenAICodingAssistant, build_coding_agent
from .mock import default_agents
from .rag import FakeRagAnswerer, OpenAIRagAnswerer, build_rag_agent
from .research import FakeResearchSummarizer, OpenAIResearchSummarizer, build_research_agent
from .sql import build_sql_agent


def build_agents(settings: Settings, *, offline: bool) -> dict:
    agents = default_agents()
    if settings.database_url_app:
        store = PGVectorStore(settings.database_url_app, settings.embedding_dimensions)
        embeddings = FakeEmbeddings() if offline else OpenAIEmbeddings(settings.embedding_model)
        answerer = FakeRagAnswerer() if offline else OpenAIRagAnswerer(settings)
        agents["rag"] = build_rag_agent(store=store, embeddings=embeddings, answerer=answerer,
                                         settings=settings)
    if settings.database_url_readonly:
        drafter = FakeSqlDrafter() if offline else OpenAISqlDrafter(settings)
        executor = PostgresSqlExecutor(settings.database_url_readonly,
                                        row_limit=settings.sql_row_limit,
                                        timeout_seconds=settings.sql_timeout_seconds)
        agents["sql"] = build_sql_agent(drafter=drafter, executor=executor, settings=settings)
    if settings.searxng_base_url:
        search = FakeSearchClient() if offline else SearXNGSearchClient(settings.searxng_base_url)
        summarizer = FakeResearchSummarizer() if offline else OpenAIResearchSummarizer(settings)
        agents["research"] = build_research_agent(search=search, summarizer=summarizer,
                                                    settings=settings)
    assistant = FakeCodingAssistant() if offline else OpenAICodingAssistant(settings)
    agents["coding"] = build_coding_agent(assistant=assistant, settings=settings)
    return agents
