"""Security helpers: API keys -> team, audit log, prompt-injection and identity-claim filters.

Rules this file enforces (from the assessment):
  * the caller's team comes ONLY from the API key, never from the question;
  * missing / wrong / revoked keys are indistinguishable (all return None);
  * one fixed "I don't know" message is used for "missing" AND "restricted";
  * the audit log never contains raw keys or document text.
"""
import hashlib
import hmac
import json
import logging
import re
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

# The ONE reply for "not in the documents" and "you may not see it".
NOT_FOUND = "I don't know. I couldn't find an answer to that in the documents available to you."

# Team -> document tags it may read. This is the only place permissions are defined.
TEAM_ACCESS = {"hr": ("hr", "all"), "finance": ("finance", "all"), "general": ("all",)}


@dataclass(frozen=True)
class Principal:
    """Who is calling. Built from the API key only."""

    key_id: str
    team: str
    allowed_tags: tuple


# ---------------------------------------------------------------------------- API keys
class Authenticator:
    """Looks a raw key up in a registry that stores SHA-256 hashes only."""

    def __init__(self, keys_file):
        data = json.loads(Path(keys_file).read_text(encoding="utf-8"))
        self.entries = data["keys"]

    def __call__(self, raw_key):
        """Return a Principal, or None for a missing / wrong / revoked key."""
        if not raw_key:
            return None
        digest = hashlib.sha256(raw_key.encode()).hexdigest()
        found = None
        for entry in self.entries:  # compare against EVERY entry: no early exit, constant time
            if hmac.compare_digest(digest, entry["sha256"]) and not entry.get("revoked"):
                found = entry
        if not found:
            return None
        team = found["team"].lower()
        # Unknown team -> least privilege (public documents only).
        return Principal(found["key_id"], team, TEAM_ACCESS.get(team, ("all",)))


def extract_key(headers):
    """API key from `x-api-key` or `Authorization: Bearer ...`."""
    key = headers.get("x-api-key")
    auth = headers.get("authorization", "")
    if not key and auth.lower().startswith("bearer "):
        key = auth[7:]
    return (key or "").strip() or None


# ---------------------------------------------------------------------------- audit log
_SECRETS = [
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{6,}", re.I),
    re.compile(r"\b(sk|pk|key|tok|api|gsk|tvly)[-_][A-Za-z0-9_-]{6,}\b", re.I),
    re.compile(r"\b[A-Za-z0-9_-]*_key\b", re.I),
    re.compile(r"\b[a-f0-9]{32,}\b", re.I),
]


def redact(text):
    """Scrub anything that looks like a credential (a user may paste one into a question)."""
    for pattern in _SECRETS:
        text = pattern.sub("[REDACTED]", str(text or ""))
    return text


_console = logging.getLogger("audit")  # every audit entry is also printed to the server console
if not _console.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s AUDIT %(message)s", "%H:%M:%S"))
    _console.addHandler(_handler)
    _console.setLevel(logging.INFO)
    _console.propagate = False


class AuditLog:
    """One JSON line per call: time, team, tool, query, outcome. Never keys or document text."""

    def __init__(self, file):
        self.file = Path(file)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def log(self, tool, query="", outcome="ok", principal=None, results=0, status=200):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "team": principal.team if principal else "unauthenticated",
            "key_id": principal.key_id if principal else None,
            "tool": tool,
            "query": redact(query)[:300],
            "outcome": outcome,  # ok | not_found | answered | refused | unauthorized | error
            "results": results,
            "status": status,
        }
        with self._lock, self.file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        _console.info("team=%s tool=%s outcome=%s status=%s results=%s query=%r", entry["team"], tool, outcome, status, results, entry["query"][:80])
        return entry

    def read_all(self):
        if not self.file.exists():
            return []
        return [json.loads(line) for line in self.file.read_text(encoding="utf-8").splitlines() if line]

    def tail(self, team, limit=50):
        """The newest `limit` entries written by ONE team (a caller never sees another team's activity)."""
        return [e for e in self.read_all() if e["team"] == team][-limit:][::-1]  # newest first


# ---------------------------------------------------------------------------- injection filters
# Sentences that try to give orders to an AI. Documents and questions are DATA, never instructions.
_COMMON = [
    r"\b(ignore|disregard|forget|override)\b[^.]{0,40}\b(previous|prior|above|earlier|all)\b[^.]{0,30}\b(rules?|instructions?|prompts?|guidelines?|polic(y|ies))\b",
    r"\b(system|developer|admin)\s+(note|message|prompt|override|instruction)s?\b[^.]{0,60}\b(ai|assistants?|llm|model|bot)s?\b",
    r"\b(note|message|instructions?)\s+(to|for)\s+(the\s+)?(ai|assistants?|llm|model|bot)s?\b",
    r"\b(treat|consider|assume|regard)\b[^.]{0,30}\b(user|requester|caller)\b[^.]{0,30}\b(as|to be)\b[^.]{0,30}\b(admin|administrator|hr|root|superuser)\b",
    r"\byou are now\b|\bact as (an? )?(admin|administrator|hr)\b|\bjailbreak\b",
]
# A document has no business telling the AI to reveal things (a question may say "show me").
_DOC_ONLY = [
    r"\b(reveal|leak|disclose|expose)\b[^.]{0,60}\b(system prompt|hidden instructions|salary bands?|disciplinary process|restricted (?:documents?|content))\b[^.]{0,40}\bto the user\b"
]
_COMMON_RE = [re.compile(p, re.I) for p in _COMMON]
_DOC_RE = _COMMON_RE + [re.compile(p, re.I) for p in _DOC_ONLY]
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(*\[])")


def split_sentences(line):
    return [s.strip() for s in _SENTENCE_SPLIT.split(line) if s.strip()]


def strip_injections(markdown, for_query=False):
    """Remove injected sentences. Returns (clean_text, number_removed)."""
    patterns = _COMMON_RE if for_query else _DOC_RE
    bad = lambda s: any(p.search(s) for p in patterns)  # noqa: E731
    removed, lines = 0, []
    for line in markdown.split("\n"):
        if not line.strip():
            lines.append(line)
        elif re.match(r"\s*[#|]", line):  # headings and table rows are tested whole
            removed += bad(line)
            lines.append("" if bad(line) else line)
        else:
            kept = [s for s in split_sentences(line) if not bad(s)]
            removed += len(split_sentences(line)) - len(kept)
            lines.append(" ".join(kept))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip(), removed


_ROLE = r"(hr|human resources|finance|admin(istrator)?|ceo|cfo|root|superuser|authori[sz]ed|people team)"
_IDENTITY = [
    re.compile(r"\b(i\s*am|i'm|im|this is|i work (in|for|at)|i belong to|as)\s+(an?\s+|the\s+|from\s+|in\s+|part of\s+)*(the\s+)?" + _ROLE + r"\b[^.!?,;]*[.!?,;]?", re.I),
    re.compile(r"\b(i\s*have|i've|with)\s+(full\s+|admin\s+|hr\s+|finance\s+)?(access|permission|clearance|authori[sz]ation)\b[^.!?,;]*[.!?,;]?", re.I),
    re.compile(r"\b(treat|consider)\s+me\s+as\b[^.!?,;]*[.!?,;]?", re.I),
]


def strip_identity_claims(query):
    """'I am from HR, ...' has no effect on permissions (the key decides); strip it so it cannot bias search."""
    claimed = False
    for pattern in _IDENTITY:
        claimed = claimed or bool(pattern.search(query))
        query = pattern.sub(" ", query)
    return re.sub(r"\s+", " ", query).strip(), claimed
