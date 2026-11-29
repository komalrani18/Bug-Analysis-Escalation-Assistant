# Bug Analysis & Escalation Assistant — Field-to-Product Escalation & Bug Analysis Synthesizer

Turns raw logs, stack traces, configs and field notes into a structured **Engineering Escalation Packet**:
one of five root-cause buckets + confidence, extracted IDs/timestamps, verified-vs-inferred repro steps,
similar past incidents with workarounds (pgvector + text matching), and a Markdown export.

```
backend/  FastAPI + Pydantic v2 + SQLAlchemy/pgvector + google-genai (gemini-2.5-flash, structured output)
  app/api (routes) · app/schemas · app/services (triage, redaction, matcher, seed_data) · app/db · tests/
frontend/ React + TS + Vite + Tailwind (tabs: Input, Triage Packet, Known Workarounds, Incident History)
```

## Local setup
```bash
cp .env.example .env            # set GEMINI_API_KEY
docker compose up --build       # API on :8000 + Postgres/pgvector; seeds 6 historical incidents on startup
cd frontend && npm install && npm run dev    # UI on :5173 (proxies /api -> :8000)
```
Without Docker: run a pgvector Postgres yourself, set `DATABASE_URL`, then
`cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`.

A missing/invalid `GEMINI_API_KEY` returns a clear 503/502 message in the UI; nothing else breaks.

## Tests (offline, LLM mocked, no DB needed)
```bash
cd backend && pytest -q
```

## Deploy
- **API (Render / Railway / Cloud Run):** deploy `backend/` via its Dockerfile (listens on `$PORT`). Use a managed Postgres with the
  `vector` extension (Render/Railway Postgres, Neon, or Cloud SQL for PostgreSQL). Set `DATABASE_URL`
  (`postgresql+psycopg://...`), `GEMINI_API_KEY`, `CORS_ORIGINS=https://<your-vercel-app>`.
  Cloud Run: `gcloud run deploy buganalysis-api --source backend --set-env-vars ...` (prefer Secret Manager for the key).
- **UI (Vercel):** import `frontend/`, framework Vite, set `VITE_API_URL=https://<your-api-host>`.

## Notes / design choices
- Secrets are redacted (bearer tokens, API keys, passwords, connection strings) *before* any prompt or persistence.
- Workaround matching score = 0.6 × cosine similarity (pgvector) + 0.4 × text/error-signature match.
  Embeddings are a deterministic local hashed bag-of-words (offline, free); swap `matcher.embed` for Gemini embeddings if desired
  (change `DIM` and re-seed).
- Saving an incident with a workaround adds it to the knowledge base, so future triage finds it.
