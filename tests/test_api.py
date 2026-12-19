import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))

import app as civicfix


def client(tmp_path, monkeypatch):
    monkeypatch.setattr(civicfix, "DB_PATH", tmp_path / "test.db")
    civicfix.init_db()
    return civicfix.app.test_client()


def test_health(tmp_path, monkeypatch):
    response = client(tmp_path, monkeypatch).get("/api/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_create_issue_validates_category(tmp_path, monkeypatch):
    response = client(tmp_path, monkeypatch).post("/api/issues", json={"title": "x", "description": "y", "category": "Noise", "reporter_name": "Test", "reporter_mobile": "9876543210", "latitude": 28.61, "longitude": 77.20, "severity": 3})
    assert response.status_code == 400


def test_create_and_confirm_issue(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    created = api.post("/api/issues", json={"title": "Broken tap", "description": "Leaking", "category": "Water", "reporter_name": "Test Resident", "reporter_mobile": "9876543210", "latitude": 28.61, "longitude": 77.20, "severity": 4})
    assert created.status_code == 201
    issue_id = created.json["id"]
    confirmed = api.post(f"/api/issues/{issue_id}/confirm")
    assert confirmed.status_code == 200
    assert confirmed.json["confirmations"] == 1
    assert confirmed.json["priority"] >= 45


def test_duplicate_suggestion_and_csv_export(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    payload = {"title": "Broken street light", "description": "Dark at night", "category": "Streetlight", "reporter_name": "Test Resident", "reporter_mobile": "9876543210", "latitude": 28.61, "longitude": 77.20, "severity": 5}
    first = api.post("/api/issues", json=payload)
    assert first.status_code == 201
    second = api.post("/api/issues", json={**payload, "title": "Broken street light again"})
    assert second.status_code == 201
    assert second.json["possible_duplicates"][0]["reason"] == "within 150 metres"
    export = api.get("/api/issues/export")
    assert export.status_code == 200
    assert "priority" in export.text.splitlines()[0]


def test_controlled_volunteer_and_officer_workflow(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    created = api.post("/api/issues", json={"title": "Unsafe open manhole", "description": "Uncovered near the road", "category": "Open manhole", "reporter_name": "Asha", "reporter_mobile": "9999999999", "latitude": 28.61, "longitude": 77.20, "severity": 5})
    assert created.status_code == 201
    issue_id = created.json["id"]
    login = api.post("/api/auth/login", json={"email": "volunteer@civicfix.demo", "password": "volunteer123"})
    assert login.status_code == 200
    verified = api.post(f"/api/issues/{issue_id}/field-verify", json={"latitude": 10.0, "longitude": 10.0, "witness_count": 4, "preexisting_status": "pre_existing", "notes": "Four local residents confirmed it."})
    assert verified.status_code == 200
    assert verified.json["field_verification"]["witness_count"] == 4
    assert verified.json["field_verification"]["verified"] is True
    api.post(f"/api/issues/{issue_id}/confirm")
    api.post(f"/api/issues/{issue_id}/confirm")
    forbidden = api.post(f"/api/issues/{issue_id}/transition", json={"status": "In Progress"})
    assert forbidden.status_code == 401
    api.post("/api/auth/logout")
    api.post("/api/auth/login", json={"email": "officer@civicfix.demo", "password": "officer123"})
    assert api.post(f"/api/issues/{issue_id}/transition", json={"status": "In Progress"}).status_code == 200
    assert api.post(f"/api/issues/{issue_id}/transition", json={"status": "Resolved"}).status_code == 200
    assert api.get(f"/api/issues/{issue_id}").json["reward_points"] >= 30
