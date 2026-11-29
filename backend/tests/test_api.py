def test_triage_endpoint(client):
    r = client.post("/api/triage", json={"logs": "ERROR 403 Forbidden storage.objects.get", "config": "API_TOKEN=abc123"})
    assert r.status_code == 200
    j = r.json()
    assert j["packet"]["bucket"] == "Permissions / Auth"
    assert j["redactions"] == 1
    assert j["matches"] and j["markdown"].startswith("# [P1]")


def test_triage_requires_input(client):
    assert client.post("/api/triage", json={}).status_code == 422


def test_missing_api_key_message(client, monkeypatch):
    from app.api.routes import get_synth
    from app.main import app
    from app.services import triage as T
    app.dependency_overrides[get_synth] = lambda: T.synthesize
    monkeypatch.setattr(T.settings, "gemini_api_key", "")
    r = client.post("/api/triage", json={"logs": "x"})
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]


def test_save_incident_grows_kb(client, repo):
    from tests.conftest import FAKE
    n = len(repo.kb)
    r = client.post("/api/incidents", json={"packet": FAKE.model_dump(), "workaround": "Grant objectViewer", "status": "Verified Workaround"})
    assert r.status_code == 200 and len(repo.kb) == n + 1
    assert len(client.get("/api/incidents").json()) == 1


def test_presets(client):
    assert len(client.get("/api/presets").json()) == 4
