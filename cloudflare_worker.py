from datetime import datetime, timezone
from flask import Flask, Response, jsonify, request, session
from pyodide.ffi import run_sync
from workers import wsgi

app = Flask(__name__)
app.secret_key = "civicfix-cloudflare-demo-only"

ISSUES = [
    {"id": 1, "title": "Large pothole near Gate 2", "description": "Two-wheelers are swerving into the bus lane.", "category": "Pothole", "location": "Green Park Gate 2", "latitude": 28.6139, "longitude": 77.2090, "severity": 4, "status": "Verified", "confirmations": 8, "priority": 88},
    {"id": 2, "title": "Overflowing bin beside market", "description": "Waste is spilling onto the walkway.", "category": "Garbage", "location": "Riverfront Market", "latitude": 28.6250, "longitude": 77.2210, "severity": 3, "status": "In Progress", "confirmations": 12, "priority": 84},
    {"id": 3, "title": "Open manhole near Shanti Nagar", "description": "Uncovered and unsafe for pedestrians.", "category": "Open manhole", "location": "Shanti Nagar Block C", "latitude": 28.6010, "longitude": 77.1950, "severity": 5, "status": "Reported", "confirmations": 5, "priority": 92},
]

MISSION = {"country": "India", "state": "Delhi", "city": "Nivora City", "wards": [{"id": "W-01", "name": "Green Park", "score": 91, "open": 8, "resolved": 142, "rate": 94, "response_hours": 11, "repeat_sites": 2, "volunteers": 38}, {"id": "W-02", "name": "Shanti Nagar", "score": 78, "open": 23, "resolved": 118, "rate": 82, "response_hours": 19, "repeat_sites": 6, "volunteers": 24}, {"id": "W-03", "name": "Riverfront", "score": 66, "open": 41, "resolved": 96, "rate": 71, "response_hours": 31, "repeat_sites": 11, "volunteers": 17}], "critical_alerts": ["Open manhole reported near Riverfront Market", "Drainage SLA breached in Shanti Nagar", "Repeated dumping hotspot detected at Ward W-03"], "prevention": [{"location": "Riverfront Market", "pattern": "Garbage dumping repeated 9 times", "recommendation": "Add covered bin + evening pickup route"}, {"location": "Shanti Nagar Block C", "pattern": "Drainage blockage repeated 4 times", "recommendation": "Schedule permanent engineering inspection"}]}

USERS = {"admin@civicfix.demo": ("admin123", "admin"), "volunteer@civicfix.demo": ("volunteer123", "volunteer"), "officer@civicfix.demo": ("officer123", "field_officer"), "manager@civicfix.demo": ("manager123", "department_manager"), "finance@civicfix.demo": ("finance123", "finance_officer"), "moderator@civicfix.demo": ("moderator123", "moderator"), "auditor@civicfix.demo": ("auditor123", "auditor")}


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "mode": "Cloudflare demo", "service": "CivicFix"})


@app.get("/api/issues")
def issues():
    category = request.args.get("category")
    return jsonify([item for item in ISSUES if not category or category == "All" or item["category"] == category])


@app.post("/api/issues")
def create_issue():
    data = request.form.to_dict() or (request.get_json(silent=True) or {})
    if not data.get("title") or not data.get("latitude") or not data.get("longitude"):
        return jsonify({"error": "Title and GPS location are required in the live demo."}), 400
    item = {"id": len(ISSUES) + 1, "title": data["title"], "description": data.get("description", ""), "category": data.get("category", "Garbage"), "location": f"{float(data['latitude']):.5f}, {float(data['longitude']):.5f}", "latitude": float(data["latitude"]), "longitude": float(data["longitude"]), "severity": int(data.get("severity", 3)), "status": "Reported", "confirmations": 0, "priority": int(data.get("severity", 3)) * 10}
    ISSUES.append(item)
    return jsonify(item), 201


@app.post("/api/issues/<int:issue_id>/confirm")
def confirm(issue_id):
    item = next((row for row in ISSUES if row["id"] == issue_id), None)
    if not item: return jsonify({"error": "Issue not found"}), 404
    item["confirmations"] += 1; item["priority"] += 2
    return jsonify(item)


@app.get("/api/issues/<int:issue_id>")
def issue(issue_id):
    item = next((row for row in ISSUES if row["id"] == issue_id), None)
    return jsonify(item or {"error": "Issue not found"}), 200 if item else 404


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}; account = USERS.get(data.get("email"))
    if not account or account[0] != data.get("password"): return jsonify({"error": "Invalid demo credentials"}), 401
    session["user"] = {"email": data["email"], "role": account[1]}; return jsonify(session["user"])


@app.get("/api/auth/me")
def me(): return jsonify(session.get("user"))


@app.get("/api/admin/overview")
def overview(): return jsonify({"total": len(ISSUES), "open": len([x for x in ISSUES if x["status"] != "Resolved"]), "resolved": 0, "resolution_rate": 0, "statuses": {"Reported": 1, "Verified": 1, "In Progress": 1}, "categories": {"Pothole": 1, "Garbage": 1, "Open manhole": 1}, "top_locations": [["Riverfront Market", 1]], "priority_total": sum(x["priority"] for x in ISSUES), "sla_breaches": 1})


@app.get("/api/public/transparency")
def transparency(): return jsonify({"total": 142, "resolved": 118, "resolution_rate": 83.1, "cleanliness_score": 84, "departments": {"Sanitation": 42, "Roads": 31, "Drainage": 26}, "heatmap": [{"latitude": x["latitude"], "longitude": x["longitude"], "category": x["category"], "status": x["status"]} for x in ISSUES]})


@app.get("/api/demo/mission")
def mission(): return jsonify(MISSION)


@app.get("/api/rewards")
def rewards(): return jsonify({"points": 70, "redeemed_points": 0, "available_points": 70, "available_inr": 7, "reports": 3, "badge": "Community Reporter", "history": []})


@app.post("/api/rewards/redeem")
def redeem(): return jsonify({"status": "Pending admin approval", "points": int((request.get_json(silent=True) or {}).get("points", 100)), "amount_inr": 10})


@app.get("/")
@app.get("/<path:path>")
def frontend(path=""):
    assets = request.environ["workers.env"].ASSETS
    asset_response = run_sync(assets.fetch(f"https://assets.local/{path}"))
    body = run_sync(asset_response.bytes())
    return Response(body, status=asset_response.status, headers=asset_response.headers)


Default = wsgi.entrypoint(app)
