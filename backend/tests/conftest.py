import pytest
from fastapi.testclient import TestClient

from app.api.routes import get_repo, get_synth
from app.db.repo_memory import InMemoryRepo
from app.main import app
from app.schemas.models import LLMTriage

FAKE = LLMTriage(
    title="Rollout blocked by 403 on artifact bucket", severity="P1", bucket="Permissions / Auth", confidence=0.93,
    rationale="Log shows 403 Forbidden storage.objects.get for runtime SA.", run_id="deploy-7f3a",
    timestamps=["2025-03-14T09:12:41Z"], service="model-loader", error_codes=["403 Forbidden storage.objects.get"],
    environment="prod", affected_scope="acme-prod rollout", field_impact="Prod rollout blocked.",
    evidence=["403 Forbidden: storage.objects.get denied"],
    repro_steps=[{"step": "Start rollout for acme-prod", "verified": True}, {"step": "Check IAM policy", "verified": False}],
    workaround=None, next_steps=["Add IAM preflight check"])


@pytest.fixture()
def repo():
    return InMemoryRepo()


@pytest.fixture()
def client(repo):
    app.dependency_overrides[get_repo] = lambda: repo
    app.dependency_overrides[get_synth] = lambda: (lambda prompt: FAKE)
    yield TestClient(app)  # no `with`: skips lifespan/DB
    app.dependency_overrides.clear()
