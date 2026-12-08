"""The three MCP tools + `ask`, shared by the REST API and the MCP server. Each call writes ONE audit-log entry.

None of these functions takes a team argument: the caller is always the `principal` built from the API key.
"""
from security import strip_identity_claims, strip_injections


class Service:
    def __init__(self, agent, audit):
        self.agent, self.kb, self.audit = agent, agent.kb, audit

    def search_knowledge(self, principal, query, top_k=5):
        """Relevant sections (with citations) from the caller's own scope; [] when nothing relevant."""
        evidence = self.agent.find_evidence(principal, query)[:top_k]
        results = [{"doc_id": e["chunk"].doc_id, "title": e["chunk"].title, "version": e["chunk"].version, "date": e["chunk"].date,
                    "section_id": e["chunk"].section_id, "section": e["chunk"].section, "label": e["chunk"].label, "text": e["chunk"].text}
                   for e in evidence]
        self.audit.log("search_knowledge", query, "ok" if results else "not_found", principal, len(results))
        return results

    def get_document_section(self, principal, doc_id, section_id):
        """Full section, or None. A forbidden section and an invented one give the SAME answer (None)."""
        chunk = self.kb.get_section(principal, doc_id, section_id)
        self.audit.log("get_document_section", f"{doc_id}#{section_id}", "ok" if chunk else "not_found", principal, 1 if chunk else 0)
        if not chunk:
            return None
        return {"doc_id": chunk.doc_id, "title": chunk.title, "version": chunk.version, "date": chunk.date,
                "section_id": chunk.section_id, "section": chunk.section, "label": chunk.label, "text": chunk.text}

    def list_sources(self, principal, doc_id=None):
        docs = self.kb.visible_docs(principal)
        if doc_id:
            docs = {k: v for k, v in docs.items() if k == doc_id}
        out = []
        for key, chunks in docs.items():
            c = chunks[0]
            item = {"doc_id": key, "title": c.title, "team": c.team, "version": c.version, "date": c.date, "section_count": len(chunks)}
            if doc_id:
                item["sections"] = [{"section_id": x.section_id, "title": x.section} for x in chunks]
            out.append(item)
        self.audit.log("list_sources", doc_id or "", "ok" if out else "not_found", principal, len(out))
        return out

    def ask(self, principal, question):
        result = self.agent.ask(principal, question)
        self.audit.log("ask", question, result["status"], principal, len(result["citations"]))
        return result
