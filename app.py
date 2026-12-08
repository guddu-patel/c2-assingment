"""HTTP app: REST API + MCP endpoint + demo UI, all behind API-key auth.

  POST /ask      question -> answer with citations        (LangGraph agent)
  GET  /sources  documents the caller may read
  GET  /audit    the caller's own team's recent audit-log entries
  POST /mcp      MCP over Streamable HTTP (search_knowledge, get_document_section, list_sources)
  GET  /health   liveness probe (no key, reveals nothing)
  GET  /docs     Swagger UI (OpenAPI at /openapi.json, ReDoc at /redoc)
  GET  /         demo UI (static/)

Authentication runs BEFORE any route logic. Missing, wrong and revoked keys all get the same 401.
Run:  uvicorn app:create_app --factory --port 8000
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Security
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, Field

from agent import Agent
from kb import KnowledgeBase
from mcp_server import CURRENT, build_mcp
from security import AuditLog, Authenticator, extract_key
from service import Service

MAX_QUESTION = int(os.getenv("MAX_QUERY_CHARS", "500"))
UNAUTHORIZED = {"error": "unauthorized"}


# ---------------------------------------------------------------------------- API documentation models
# These describe the replies in Swagger. (Requests are validated by hand so that a bad KEY is always
# answered with 401 before anything else, and bad input with a plain 400.)
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION, examples=["How many days of annual leave do employees get?"])


class Citation(BaseModel):
    n: int = Field(description="Number used in the answer text, e.g. [1]")
    doc_id: str
    title: str
    version: str
    date: str
    section_id: str
    section: str
    label: str = Field(description="Human readable: 'Leave Policy v2.0 — Annual Leave'")


class TraceStep(BaseModel):
    node: str = Field(description="LangGraph node: route, retrieve, grade, rewrite, answer, refuse ...")
    detail: str


class AskResponse(BaseModel):
    status: str = Field(description="'answered' or 'refused'")
    answer: str = Field(description="Quoted answer with [n] markers, or the fixed \"I don't know\" message")
    citations: list[Citation]
    route: str
    mode: str = Field(description="'extractive' (default) or 'llm'")
    trace: list[TraceStep]


class Source(BaseModel):
    doc_id: str
    title: str
    team: str
    version: str
    date: str
    section_count: int


class SourcesResponse(BaseModel):
    sources: list[Source]


class AuditEntry(BaseModel):
    ts: str
    team: str
    key_id: str | None
    tool: str = Field(description="ask | search_knowledge | get_document_section | list_sources | audit | mcp")
    query: str = Field(description="The caller's own query, with anything key-like redacted")
    outcome: str = Field(description="answered | refused | ok | not_found | unauthorized | bad_request | error")
    results: int
    status: int


class AuditResponse(BaseModel):
    team: str
    entries: list[AuditEntry]


class HealthResponse(BaseModel):
    status: str = "ok"


class Error(BaseModel):
    error: str


DESCRIPTION = """
Permission-aware question answering over company documents. Every answer cites **document and section**; if the
documents do not contain the answer (or your team may not read it) the reply is one fixed *"I don't know"* message.

**Authentication.** Click **Authorize** and enter an API key (sent as the `x-api-key` header; `Authorization: Bearer <key>`
also works). The caller's team always comes from the key, never from the question. Missing, wrong and revoked keys all
return the same `401`. Demo keys: `hr_key`, `finance_key`, `general_key` (and `revoked_key`, which is always rejected).

**MCP.** `POST /mcp` speaks MCP over Streamable HTTP (JSON-RPC) with the same header. Tools: `search_knowledge`,
`get_document_section`, `list_sources`. It is a protocol endpoint, so it is not listed below.

**Audit log.** Every call is logged (time, team, tool, query, outcome) without raw keys or document text.
"""

KEY_SCHEME = APIKeyHeader(name="x-api-key", auto_error=False, description="API key. Demo keys: hr_key, finance_key, general_key")
ERRORS = {401: {"model": Error, "description": "Missing, wrong or revoked API key (always the same reply)"}}


class McpGate:
    """Outermost ASGI layer: authenticates /mcp requests and binds the caller before MCP sees them."""

    def __init__(self, inner, mcp_app, authenticate, audit):
        self.inner, self.mcp_app, self.authenticate, self.audit = inner, mcp_app, authenticate, audit

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].rstrip("/") == "/mcp":
            headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
            principal = self.authenticate(extract_key(headers))
            if not principal:
                self.audit.log("mcp", "", "unauthorized", status=401)
                return await JSONResponse(UNAUTHORIZED, 401, headers={"WWW-Authenticate": "Bearer"})(scope, receive, send)
            token = CURRENT.set(principal)  # the MCP tools read the caller from here (never from tool arguments)
            try:
                return await self.mcp_app(scope, receive, send)
            finally:
                CURRENT.reset(token)
        return await self.inner(scope, receive, send)


def create_app(kb=None, keys_file=None, audit_file=None, docs_dir=None, chunk_mode=None):
    """Build the whole application. Tests pass a ready `kb` so the models are loaded only once."""
    root = Path(__file__).parent
    kb = kb or KnowledgeBase(docs_dir or os.getenv("DOCS_DIR", root / "data/docs"), chunk_mode or os.getenv("CHUNK_MODE", "subsection"))
    authenticate = Authenticator(keys_file or os.getenv("API_KEYS_FILE", root / "config/api_keys.json"))
    audit = AuditLog(audit_file or os.getenv("AUDIT_LOG_FILE", root / "logs/audit.log.jsonl"))
    service = Service(Agent(kb, int(os.getenv("TOP_K", "5"))), audit)

    # DNS-rebinding protection stays ON: only these Host names may reach /mcp (add yours with ALLOWED_HOSTS="mcp.example.com").
    hosts = ["localhost", "localhost:*", "127.0.0.1", "127.0.0.1:*", "[::1]", "[::1]:*", *filter(None, os.getenv("ALLOWED_HOSTS", "").split(","))]
    mcp_app = build_mcp(service).streamable_http_app(
        stateless_http=True, json_response=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts),
    )

    @asynccontextmanager
    async def lifespan(_app):
        async with mcp_app.router.lifespan_context(mcp_app):  # starts the MCP session manager
            yield

    app = FastAPI(title="Secure Knowledge Assistant API", version="1.0.0", description=DESCRIPTION, lifespan=lifespan,
                  docs_url="/docs", redoc_url="/redoc", openapi_url="/openapi.json")

    def caller(request: Request, tool):
        """The principal for this request, or None (already audited as unauthorized)."""
        principal = authenticate(extract_key(request.headers))
        if not principal:
            audit.log(tool, "", "unauthorized", status=401)
        return principal

    unauthorized = lambda: JSONResponse(UNAUTHORIZED, 401, headers={"WWW-Authenticate": "Bearer"})  # noqa: E731

    @app.get("/health", response_model=HealthResponse, tags=["system"], summary="Liveness probe (no key needed)")
    def health():
        return {"status": "ok"}

    @app.post(
        "/ask", response_model=AskResponse, tags=["knowledge"], summary="Ask a question; get an answer with citations",
        dependencies=[Security(KEY_SCHEME)], responses={**ERRORS, 400: {"model": Error, "description": "Missing or too long `question`, or invalid JSON"}},
        openapi_extra={"requestBody": {"required": True, "content": {"application/json": {"schema": AskRequest.model_json_schema()}}}},
    )
    async def ask(request: Request):
        principal = caller(request, "ask")
        if not principal:
            return unauthorized()
        try:
            question = (await request.json()).get("question")
        except Exception:
            question = None
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= MAX_QUESTION:
            audit.log("ask", "", "bad_request", principal, status=400)
            return JSONResponse({"error": f'"question" is required (1-{MAX_QUESTION} characters)'}, 400)
        try:
            return service.ask(principal, question.strip())
        except Exception as err:  # never leak internals
            print(f"[ask] failed: {err!r}")
            audit.log("ask", question, "error", principal, status=500)
            return JSONResponse({"error": "internal error"}, 500)

    @app.get("/sources", response_model=SourcesResponse, tags=["knowledge"], summary="Documents your key may read",
             dependencies=[Security(KEY_SCHEME)], responses=ERRORS)
    def sources(request: Request):
        principal = caller(request, "list_sources")
        return {"sources": service.list_sources(principal)} if principal else unauthorized()

    @app.get("/audit", response_model=AuditResponse, tags=["system"], summary="Recent audit-log entries of YOUR team",
             dependencies=[Security(KEY_SCHEME)], responses=ERRORS)
    def audit_log(request: Request, limit: int = 20):
        """Newest first. A caller only ever sees entries written by its own team, never another team's activity."""
        principal = caller(request, "audit")
        if not principal:
            return unauthorized()
        audit.log("audit", "", "ok", principal)
        return {"team": principal.team, "entries": audit.tail(principal.team, max(1, min(limit, 100)))}

    app.mount("/", StaticFiles(directory=root / "static", html=True))  # demo UI (must be last)

    gate = McpGate(app, mcp_app, authenticate, audit)
    gate.service, gate.audit, gate.authenticate, gate.kb = service, audit, authenticate, kb
    return gate
