# Enterprise Multi-Agent AI Assistant

Phase 1: workflow skeleton. The Supervisor and Response agents are real.
Phase 2: the RAG Agent is now real (document ingestion + PGVector retrieval with
access filtering).
Phase 3: the SQL Agent is now real (drafts SQL against an approved schema, validates it,
executes it read-only).
Phase 4: the Coding Agent is now real (generates/reviews code as text; never executes
anything). The Research Agent is also real, but only once a SearXNG endpoint is
configured; it stays a **mock** until then.
Phase 5: independent tasks in a plan now run in parallel, every node emits structured
trace logs, and the assistant is reachable over HTTP: a FastAPI app with bearer-token
auth, per-user rate limiting, document upload, conversation history, feedback, and
SSE streaming, plus an optional Streamlit test screen.

## Setup (Python 3.11 or newer)

    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # macOS / Linux
    pip install -r requirements.txt
    copy .env.example .env          # Windows (cp on macOS / Linux)

Put your `OPENAI_API_KEY` and `OPENAI_MODEL` in `.env`. Never commit it.

### Documents / RAG (Phase 2)

Start a local PostgreSQL + pgvector database (Docker Desktop must be running):

    docker compose up -d db

Set `DATABASE_URL_APP` in `.env` (see `.env.example` for the default that matches
`docker-compose.yml`). The RAG agent only activates once `DATABASE_URL_APP` is set;
otherwise it stays a mock, same as Research/SQL/Coding.

Ingest a document from Python, or use the `POST /documents` endpoint (Phase 5):

    from app.config import load_settings
    from app.documents.embeddings import OpenAIEmbeddings
    from app.documents.ingest import ingest_shared_document
    from app.documents.store import PGVectorStore

    settings = load_settings()
    store = PGVectorStore(settings.database_url_app, settings.embedding_dimensions)
    ingest_shared_document("policy.pdf", document_id="leave-policy", title="Leave Policy",
                            access_roles=["all"], uploaded_by_roles=["admin"],
                            uploaded_by="admin1", store=store,
                            embeddings=OpenAIEmbeddings(settings.embedding_model),
                            settings=settings)

`ingest_user_attachment(...)` ingests a document visible only to one user
(`access_roles=["user:<id>"]`). Re-ingesting the same `document_id` replaces its
chunks and bumps its version (spec 8.8).

### SQL Agent (Phase 3)

`docker compose up -d db` also creates the sample `sales` schema (customers, products,
orders, order_items) and a least-privilege `assistant_readonly` Postgres role that can
only `SELECT` from `sales.*` — it is explicitly revoked from the `public` schema, so it
can never see the `documents`/`document_chunks` tables used by the RAG agent.

Set `DATABASE_URL_READONLY` in `.env` (see `.env.example`) to activate the real SQL
agent; otherwise it stays a mock. Every generated query passes through
`app/sql/validator.py` before it can run: exactly one `SELECT`/`UNION`/etc. statement,
only allow-listed tables (`app/sql/schema.py`), no write or admin keywords anywhere in
the text (including hidden in a CTE or subquery), and no denylisted functions
(`pg_sleep`, `dblink`, ...). The executor additionally enforces a DB-level
`statement_timeout` and caps rows fetched (`SQL_ROW_LIMIT`, `SQL_TIMEOUT_SECONDS`).
Business terms (revenue, active customer, last quarter, fiscal year, currency, time
zone) are defined once in `app/prompts/sql_glossary.md` so the model applies a
consistent definition instead of guessing.

### Research and Coding agents (Phase 4)

The Coding Agent needs no extra setup; it is always active once you have an OpenAI key.
It only ever returns code and review text — it never executes anything or writes to the
filesystem, and its test status is always reported as `"not_run"` (spec 9.7).

The Research Agent needs an approved search tool. This project does not run one for you:
set `SEARXNG_BASE_URL` in `.env` to a self-hosted
[SearXNG](https://github.com/searxng/searxng) instance with its JSON output format
enabled to activate the real agent; otherwise it stays a mock, same as RAG/SQL before
their infrastructure is configured. `graph.py` already strips any `sql`/`rag` results
from the Research Agent's input before it runs, so internal data can never reach an
external search query (spec 6.6).

### API, auth, and streaming (Phase 5)

Set `API_TOKENS` in `.env` to a JSON object mapping bearer tokens to the `UserContext`
the server should trust (see `.env.example`). `RATE_LIMIT_PER_MINUTE` (default 30)
caps requests per `user_id` in a sliding 60s window; over the limit returns 429.

Run the server:

    uvicorn app.api.app:create_app --factory --reload

Endpoints (all but `/health` require `Authorization: Bearer <token>`):

    GET  /health                                   liveness check, no auth
    POST /messages                                 send a message, returns the final state
    POST /messages?stream=true                     same, but as an SSE event stream
    POST /executions/{execution_id}/clarifications answer a pending clarification question
    POST /documents                                multipart upload; needs DATABASE_URL_APP
    GET  /conversations                             this user's conversation history
    POST /feedback                                  record helpful/unhelpful + a comment

`POST /messages?stream=true` emits `plan_created`, `task_started`, `task_finished`,
`clarification_needed`, `answer_token`, `error`, and `done` events as
`event: <name>\ndata: <json>\n\n`. Conversation history and feedback are kept in memory
per-process (see Known limits below).

### Local dev setup: backend + frontend together (Phase 6)

Run the API and the Next.js UI side by side for local development.

**1. Backend** (from the repo root, with the virtualenv from Setup above active):

    copy .env.example .env          # Windows (cp on macOS / Linux), if you haven't already

Set at least `API_TOKENS` in `.env` so the frontend's login screen has a token to
accept, e.g.:

    API_TOKENS={"tok_alice": {"user_id": "alice", "roles": ["employee"], "permitted_data_sources": ["sales"]}}

Then start the server:

    uvicorn app.api.app:create_app --factory --reload

By default the API only accepts cross-origin requests from
`http://localhost:3000` and `http://127.0.0.1:3000` (see `CORSMiddleware` in
`app/api/app.py`). If you serve the frontend from a different origin, set
`CORS_ALLOW_ORIGINS` in `.env` to a comma-separated list of allowed origins.

**2. Frontend** (from `web/`):

    npm install
    copy .env.example .env.local    # Windows (cp on macOS / Linux)
    npm run dev

`web/.env.local` needs `NEXT_PUBLIC_API_BASE_URL` pointing at the backend
(defaults to `http://localhost:8000` if unset — see `web/src/lib/config.ts`).
Open [http://localhost:3000](http://localhost:3000), and paste one of the
bearer tokens from `API_TOKENS` (e.g. `tok_alice`) into the login screen to
connect.

Other frontend commands (run from `web/`):

    npm run test     # vitest, run once
    npm run lint     # eslint
    npm run build    # production build / type-check

### Streamlit test screen (Phase 5)

An optional internal screen that talks to the `Assistant` directly (no server needed):

    streamlit run streamlit_app.py

## Run

    python -m pytest                # no API key or DB/search tool needed; those tests auto-skip
    python -m app.cli --mock        # no API key needed
    python -m app.cli               # uses your OpenAI key; uses real RAG/SQL/Research if configured
    uvicorn app.api.app:create_app --factory --reload   # HTTP API (Phase 5)
    streamlit run streamlit_app.py                       # test screen (Phase 5)

## Layout

    app/models.py       data contracts
    app/state.py        shared workflow state
    app/graph.py         LangGraph workflow
    app/llm.py          OpenAI and offline fake
    app/prompts/        system prompts (versioned)
    app/agents/         specialist agents (factory.py wires real vs mock)
    app/documents/      loaders, chunking, embeddings, PGVector store, ingestion
    app/sql/            schema metadata, glossary-aware drafter, validator, executor
    app/research/       search client (SearXNG + fake) and search result models
    app/api/            FastAPI app, auth, rate limiting, SSE streaming, in-memory stores
    streamlit_app.py    optional internal test screen (talks to Assistant directly)
    db/init/            Postgres init scripts (sales schema, seed data, readonly role)

## Known limits
- Workflow state, conversation history, feedback, and rate-limit counters are all kept
  in memory per-process and are lost when the program stops; there is no persistent,
  multi-process execution store yet.
- The offline mode uses simple keyword rules, not a model.
- Chunking is simple fixed-size + overlap on extracted text, not semantic splitting.
- Scanned/OCR PDFs are rejected, per spec 8.8.
- SQL agent is SELECT-only against one fixed sample schema; no per-row (RLS) filtering
  by caller identity yet, since every SQL-capable user currently shares one read-only
  account.
- Research Agent does not run a bundled SearXNG instance; you must point it at one you
  already run, or it stays a mock.
- Coding Agent never executes code or runs real static analysis; it only generates text.
- `answer_token` streaming events replay the already-composed final answer in chunks;
  they are not true token-by-token model streaming interleaved with graph execution.
- No full web UI yet; the Streamlit screen is an internal test tool, not the Phase 6
  Next.js UI.

## Documents
- `docs/enterprise_multi_agent_master_requirements_v1.4.txt`: requirements
- `docs/design/office-main-screen.png`: approved direction for the main screen
- `docs/design/chat-detail-screen.png`: chat detail screen
- Live design preview (private to its owner unless shared):
  https://claude.ai/artifact/27DAhkqRkicqDBWAaKPMUc

The screens are a design preview. The user interface is built in Phase 6.
