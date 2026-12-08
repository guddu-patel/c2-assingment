"""Shared fixtures: ONE app (models are loaded once) with a temporary audit log."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from questions import KEYS  # noqa: E402


@pytest.fixture(scope="session")
def gate(tmp_path_factory):
    return create_app(audit_file=tmp_path_factory.mktemp("logs") / "audit.jsonl")


@pytest.fixture(scope="session")
def client(gate):
    with TestClient(gate, base_url="http://localhost") as c:  # starts the app lifespan (MCP session manager)
        yield c


def ask(client, key, question):
    """POST /ask with a demo key name (hr / finance / general) and return the JSON reply."""
    r = client.post("/ask", json={"question": question}, headers={"x-api-key": KEYS[key]})
    assert r.status_code == 200, r.text
    return r.json()


def mcp_call(client, key_value, name, arguments):
    """Raw MCP JSON-RPC tool call over HTTP; returns (http_status, tool text)."""
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
    if key_value:
        headers["x-api-key"] = key_value
    r = client.post("/mcp", json=body, headers=headers)
    if r.status_code != 200:
        return r.status_code, r.text
    content = r.json()["result"]["content"]
    return 200, "".join(c.get("text", "") for c in content)
