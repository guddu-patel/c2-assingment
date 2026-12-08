"""Knowledge base: load Markdown docs, split into sections, build one search index PER permission scope.

Pipeline (assessment: "section split, team/date/version metadata, embeddings, rerank"):
  1. parse front matter (title, doc_id, team, date, version)  - keep only the latest version of each doc_id
  2. strip injected instructions, split by section (### subsection or ## chapter)
  3. embed every section with a free local model (sentence-transformers)
  4. search = BM25 + embeddings fused with reciprocal-rank fusion, then reranked by a free cross-encoder

Access control: each team's index contains ONLY the sections that team may read, so a restricted
section is never scored, never ranked and never counted - it simply does not exist for that caller.
"""
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from security import split_sentences, strip_injections

EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")  # free, ~90 MB, CPU
RERANK_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")  # free, ~90 MB, CPU

_models = {}


def models():
    """Load the two free local models once (first call downloads them from Hugging Face)."""
    if not _models:
        from sentence_transformers import CrossEncoder, SentenceTransformer

        _models["embed"] = SentenceTransformer(EMBED_MODEL)
        _models["rerank"] = CrossEncoder(RERANK_MODEL)
    return _models["embed"], _models["rerank"]


# ---------------------------------------------------------------------------- data classes
@dataclass
class Chunk:
    id: str  # "doc_id#section_id", e.g. "all-employee-handbook#5.3"
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section_id: str
    section: str  # heading (with chapter when there is one)
    label: str  # "Leave Policy v2.0 — Annual Leave": what citations show
    kind: str  # "body" or "reference" (FAQ / glossary / appendix)
    text: str
    units: list = field(default_factory=list)  # sentences / list items / table rows
    injections_removed: int = 0


# ---------------------------------------------------------------------------- parsing
def _front_matter(raw):
    raw = raw.lstrip("\ufeff").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?", raw, re.S)
    if not m:
        raise ValueError("missing front matter")
    meta = dict(re.findall(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", m.group(1), re.M))
    meta = {k: v.strip() for k, v in meta.items()}
    for required in ("title", "doc_id", "team", "date", "version"):
        if not meta.get(required):
            raise ValueError(f'front matter is missing "{required}"')
    meta["team"] = meta["team"].lower()
    return meta, raw[m.end():]


def _version_key(v):
    return [int(p) if p.isdigit() else 0 for p in str(v).split(".")]


def load_documents(docs_dir):
    """Read all .md files; keep only the newest version of each doc_id (older ones are never served)."""
    best = {}
    for path in sorted(Path(docs_dir).glob("*.md")):
        try:
            meta, body = _front_matter(path.read_text(encoding="utf-8"))
        except ValueError as err:
            print(f"[ingest] skipped {path.name}: {err}")
            continue
        old = best.get(meta["doc_id"])
        if not old or (_version_key(meta["version"]), meta["date"]) > (_version_key(old[0]["version"]), old[0]["date"]):
            best[meta["doc_id"]] = (meta, body)
    return list(best.values())


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _plain(text):
    """Remove Markdown emphasis so quoted sentences read cleanly."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def split_units(text):
    """Smallest quotable pieces: table rows ("Band: C; Salary: 90,000 to 130,000"), list items, FAQ lines, sentences."""
    units, last_prose = [], ""
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line or line.startswith("#"):
            continue
        if line.startswith("|"):  # table: header, separator, rows
            cells = lambda s: [_plain(c) for c in s.strip().strip("|").split("|")]  # noqa: E731
            header = cells(line)
            i += 1
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = cells(lines[i])
                units.append({"text": "; ".join(f"{h}: {c}" for h, c in zip(header, row)), "context": last_prose, "row": True})
                i += 1
            continue
        item = re.match(r"^(?:[-*+]|\d+[.)])\s+(.*)$", line)
        pieces = [item.group(1)] if item else ([line] if re.match(r"^\*\*[^*]+\?\*\*\s+\S", line) else split_sentences(line))
        for piece in pieces:
            piece = _plain(piece)
            if piece:
                units.append({"text": piece, "context": units[-1]["text"] if units else "", "row": False})
                last_prose = piece
    return units


def chunk_document(meta, body, mode="subsection"):
    """Split by headings. subsection: '###' (handbook) or '##' (short docs); chapter: '##' only."""
    sections, chapter, current = [], None, None
    for line in body.split("\n"):
        h2, h3 = re.match(r"^##\s+(.+?)\s*$", line), re.match(r"^###\s+(.+?)\s*$", line)
        if h2:
            chapter = h2.group(1)
            current = {"chapter": chapter, "heading": chapter, "lines": []}
            sections.append(current)
        elif h3 and mode == "subsection":
            current = {"chapter": chapter, "heading": h3.group(1), "lines": []}
            sections.append(current)
        elif current:
            current["lines"].append(line)

    chunks, used = [], set()
    for sec in sections:
        clean, removed = strip_injections("\n".join(sec["lines"]))
        if not re.sub(r"\s+", "", clean):
            continue
        numbered = re.match(r"^(\d+(?:\.\d+)*)\.?\s", sec["heading"])
        section_id = numbered.group(1) if numbered else _slug(sec["heading"])
        while section_id in used:
            section_id += "-2"
        used.add(section_id)
        heading = _plain(sec["heading"])
        chapter_title = _plain(sec["chapter"]) if sec["chapter"] and sec["chapter"] != sec["heading"] else None
        section = f"{chapter_title} › {heading}" if chapter_title else heading
        reference = re.search(r"glossary|frequently asked|appendi(x|ces)", sec["chapter"] or sec["heading"], re.I)
        chunks.append(Chunk(
            id=f"{meta['doc_id']}#{section_id}", doc_id=meta["doc_id"], title=meta["title"], team=meta["team"],
            date=meta["date"], version=meta["version"], section_id=section_id, section=section,
            label=f"{meta['title']} v{meta['version']} — {section}", kind="reference" if reference else "body",
            text=clean, units=split_units(clean), injections_removed=removed,
        ))
    return chunks


# ---------------------------------------------------------------------------- search
_STOP = set("a an the is are was were be do does did can could should would will of in on at to for from by with about as and or if what which who whom how when where why my me i we our you your it its there this that".split())


def tokens(text):
    """Lower-case words with a crude plural strip, for BM25."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace(",", ""))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words if w not in _STOP]


class Scope:
    """The search index for ONE permission scope (built only from sections that scope may read)."""

    def __init__(self, chunks, vectors):
        self.chunks, self.vectors = chunks, vectors
        self.bm25 = BM25Okapi([tokens(f"{c.label} {c.label} {c.text}") for c in chunks])  # title/heading counted twice


class KnowledgeBase:
    def __init__(self, docs_dir, mode="subsection"):
        self.docs = load_documents(docs_dir)
        self.chunks = [c for meta, body in self.docs for c in chunk_document(meta, body, mode)]
        embed, _ = models()
        self.vectors = embed.encode([f"{c.label}. {c.text}" for c in self.chunks], normalize_embeddings=True, batch_size=32, show_progress_bar=False)
        self._scopes = {}

    def scope(self, principal):
        key = tuple(sorted(principal.allowed_tags))
        if key not in self._scopes:
            idx = [i for i, c in enumerate(self.chunks) if c.team in key]
            self._scopes[key] = Scope([self.chunks[i] for i in idx], self.vectors[idx])
        return self._scopes[key]

    def search(self, principal, query, top_k=5, candidates=12):
        """Hybrid search inside the caller's scope. Returns [(chunk, rerank_score)] best first."""
        scope = self.scope(principal)
        if not scope.chunks or not tokens(query):
            return []
        embed, rerank = models()
        sparse = scope.bm25.get_scores(tokens(query))
        dense = scope.vectors @ embed.encode(query, normalize_embeddings=True, show_progress_bar=False)
        fused = np.zeros(len(scope.chunks))
        for scores in (sparse, dense):  # reciprocal-rank fusion
            for rank, i in enumerate(np.argsort(-scores)[:25]):
                fused[i] += 1.0 / (60 + rank)
        top = [int(i) for i in np.argsort(-fused)[:candidates]]
        # Cross-encoder rerank: reads question + section together.
        scores = rerank.predict([(query, f"{scope.chunks[i].label}. {scope.chunks[i].text}") for i in top])
        best = sorted(zip(top, scores), key=lambda p: -p[1])[:top_k]
        return [(scope.chunks[i], float(s)) for i, s in best]

    def get_section(self, principal, doc_id, section_id):
        """None for a forbidden section AND for one that does not exist: callers cannot tell them apart."""
        return next((c for c in self.scope(principal).chunks if c.doc_id == doc_id and c.section_id == section_id), None)

    def visible_docs(self, principal):
        docs = {}
        for c in self.scope(principal).chunks:
            docs.setdefault(c.doc_id, []).append(c)
        return docs

