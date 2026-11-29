from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, Integer, String, Text, create_engine, func, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.config import settings
from app.services.matcher import DIM, KBEntry, embed
from app.services.seed_data import KB_SEED

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class KBIncident(Base):
    __tablename__ = "kb_incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    bucket: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50))
    error_signature: Mapped[str] = mapped_column(String(300), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    workaround: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding = mapped_column(Vector(DIM))


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    severity: Mapped[str] = mapped_column(String(2))
    bucket: Mapped[str] = mapped_column(String(50))
    packet: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


def init_db() -> None:
    with engine.begin() as c:
        c.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        if s.scalar(select(func.count()).select_from(KBIncident)) == 0:
            for k in KB_SEED:
                s.add(KBIncident(**k, embedding=embed(f"{k['title']} {k['error_signature']} {k['summary']}")))
            s.commit()


def get_session():
    with SessionLocal() as s:
        yield s


class PgRepo:
    def __init__(self, session):
        self.s = session

    def search(self, vec, limit):
        d = KBIncident.embedding.cosine_distance(vec)
        rows = self.s.execute(select(KBIncident, d.label("d")).order_by(d).limit(limit)).all()
        return [KBEntry(r.id, r.title, r.bucket, r.status, r.error_signature, r.summary, r.workaround, 1 - float(dist))
                for r, dist in rows]

    def add_kb(self, title, bucket, status, signature, summary, workaround):
        row = KBIncident(title=title, bucket=bucket, status=status, error_signature=signature, summary=summary,
                         workaround=workaround, embedding=embed(f"{title} {signature} {summary}"))
        self.s.add(row); self.s.commit()
        return row.id

    def save_incident(self, packet: dict) -> int:
        row = Incident(title=packet["title"], severity=packet["severity"], bucket=packet["bucket"], packet=packet)
        self.s.add(row); self.s.commit()
        return row.id

    def list_incidents(self):
        rows = self.s.scalars(select(Incident).order_by(Incident.id.desc()).limit(100)).all()
        return [{"id": r.id, "title": r.title, "severity": r.severity, "bucket": r.bucket,
                 "created_at": r.created_at.isoformat(), "packet": r.packet} for r in rows]
