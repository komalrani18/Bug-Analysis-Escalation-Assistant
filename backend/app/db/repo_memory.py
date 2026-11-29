from app.services.matcher import KBEntry, cosine, embed
from app.services.seed_data import KB_SEED


class InMemoryRepo:
    """Same interface as PgRepo; used by tests / DB-less demos."""

    def __init__(self):
        self.kb = [KBEntry(i + 1, **k) for i, k in enumerate(KB_SEED)]
        self.incidents: list[dict] = []

    def search(self, vec, limit):
        scored = [KBEntry(**{**e.__dict__, "vector_score": cosine(vec, embed(f"{e.title} {e.error_signature} {e.summary}"))})
                  for e in self.kb]
        return sorted(scored, key=lambda e: e.vector_score, reverse=True)[:limit]

    def add_kb(self, title, bucket, status, signature, summary, workaround):
        self.kb.append(KBEntry(len(self.kb) + 1, title, bucket, status, signature, summary, workaround))
        return len(self.kb)

    def save_incident(self, packet):
        self.incidents.append({"id": len(self.incidents) + 1, "title": packet["title"], "severity": packet["severity"],
                               "bucket": packet["bucket"], "created_at": "", "packet": packet})
        return len(self.incidents)

    def list_incidents(self):
        return list(reversed(self.incidents))
