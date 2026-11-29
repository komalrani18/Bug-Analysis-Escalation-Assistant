from fastapi import APIRouter, Depends, HTTPException

from app.db.database import PgRepo, get_session
from app.schemas.models import SaveRequest, TriageRequest, TriageResponse
from app.services import triage as T
from app.services.matcher import find_matches
from app.services.redaction import redact
from app.services.seed_data import PRESETS

router = APIRouter(prefix="/api")


def get_repo(session=Depends(get_session)):
    return PgRepo(session)


def get_synth():
    return T.synthesize


@router.get("/presets")
def presets():
    return PRESETS


@router.post("/triage", response_model=TriageResponse)
def triage(req: TriageRequest, repo=Depends(get_repo), synth=Depends(get_synth)):
    total = 0
    if req.redact:
        for f in ("logs", "trace", "config", "notes"):
            clean, n = redact(getattr(req, f))
            setattr(req, f, clean)
            total += n
    prompt = T.build_prompt(req)
    try:
        packet = synth(prompt)
    except T.TriageError as e:
        raise HTTPException(e.status, str(e))
    query = f"{packet.title} {' '.join(packet.error_codes)} {' '.join(packet.evidence)} {prompt}"
    matches = find_matches(repo, query, packet.error_codes)
    return TriageResponse(packet=packet, matches=matches, redactions=total, markdown=T.render_markdown(packet, matches))


@router.post("/incidents")
def save_incident(req: SaveRequest, repo=Depends(get_repo)):
    p = req.packet
    iid = repo.save_incident(p.model_dump())
    kb_id = None
    if req.workaround and req.workaround.strip():
        sig = p.error_codes[0] if p.error_codes else (p.evidence[0][:200] if p.evidence else "")
        kb_id = repo.add_kb(p.title, p.bucket, req.status, sig, p.field_impact, req.workaround.strip())
    return {"incident_id": iid, "knowledge_id": kb_id}


@router.get("/incidents")
def incidents(repo=Depends(get_repo)):
    return repo.list_incidents()
