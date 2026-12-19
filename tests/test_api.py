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
    assert api.post(f"/api/issues/{issue_id}/confirm").status_code == 200
    assert api.post(f"/api/issues/{issue_id}/confirm").status_code == 409
    assert civicfix.app.test_client().post(f"/api/issues/{issue_id}/confirm").status_code == 200
    forbidden = api.post(f"/api/issues/{issue_id}/transition", json={"status": "In Progress"})
    assert forbidden.status_code == 401
    api.post("/api/auth/logout")
    api.post("/api/auth/login", json={"email": "officer@civicfix.demo", "password": "officer123"})
    assert api.post(f"/api/issues/{issue_id}/transition", json={"status": "In Progress"}).status_code == 200
    assert api.post(f"/api/issues/{issue_id}/transition", json={"status": "Resolved"}).status_code == 200
    assert api.get(f"/api/issues/{issue_id}").json["reward_points"] >= 30


def test_public_projection_and_status_guards(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    assert api.get("/api/admin/overview").status_code == 401
    assert api.patch("/api/issues/3/status", json={"status": "Resolved"}).status_code == 401
    api.post("/api/auth/login", json={"email": "admin@civicfix.demo", "password": "admin123"})
    assert api.patch("/api/issues/3/status", json={"status": "Resolved"}).status_code == 409
    assert api.post("/api/issues/3/transition", json={"status": "Verified"}).status_code == 409
    assert api.post("/api/issues/3/assign", json={"department": "Roads", "assigned_to": "Team 1"}).json["status"] == "Reported"
    check = dict(latitude=28, longitude=77, preexisting_status="unclear", witness_count=4, notes="PRIVATE FIELD NOTE")
    for change in ({"witness_count": 6}, {"latitude": 160}):
        assert api.post("/api/issues/3/field-verify", json={**check, **change}).status_code == 400
    assert api.post("/api/issues/3/field-verify", json=check).status_code == 200
    assert api.post("/api/issues/3/field-verify", json=check).status_code == 409
    token = api.post("/api/issues/3/qr").json["verification_token"]
    api.post("/api/auth/logout")
    for url in ("/api/issues", "/api/issues/3", "/api/public/transparency", "/api/issues/export"):
        result = api.get(url)
        assert result.status_code == 200
        for private in ("reporter_mobile", "0000000000", "reporter_name", "PRIVATE FIELD NOTE", "verified_by", token):
            assert private not in result.text


def test_board_receipt_and_filters(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    for category in ("Pothole", "Streetlight", "Garbage", "Water", "Drainage", "Safety"):
        items = api.get("/api/issues?category=" + category).json
        assert items and all(x["category"] == category for x in items)
        assert all(sum(x["priority_factors"].values()) == x["priority"] for x in items)
    assert api.get("/api/issues/1/pdf").data.startswith(b"%PDF")
    assert api.post("/api/issues/8/confirm").status_code == 409
    assert civicfix.csv_safe("  =SUM(1)") == "'  =SUM(1)"
