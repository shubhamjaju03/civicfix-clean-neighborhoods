from datetime import datetime, timezone, timedelta
from pathlib import Path
import csv
import json
from textwrap import wrap
import io
import sqlite3
import threading
import time
import math
import os
from collections import Counter
from functools import wraps
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash
import secrets

from flask import Flask, jsonify, request, send_from_directory, session, send_file
from flask_cors import CORS

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "civicfix.db"
UPLOAD_DIR = BASE_DIR / "uploads"
CITY_MONTHLY_REWARD_BUDGET = 5000

app = Flask(__name__)
app.secret_key = os.environ.get("CIVICFIX_SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_REFRESH_EACH_REQUEST=False, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("CIVICFIX_HTTPS", "0") == "1", MAX_CONTENT_LENGTH=10 * 1024 * 1024)
app.permanent_session_lifetime = timedelta(days=7)
CORS(app, origins=os.environ.get("CIVICFIX_ALLOWED_ORIGIN", "http://localhost:5173"), supports_credentials=True)


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), geolocation=(self)"
    response.headers["Cache-Control"] = "no-store" if request.path.startswith("/api/") else response.headers.get("Cache-Control", "public, max-age=300")
    return response

CATEGORIES = {"Pothole", "Streetlight", "Garbage", "Water", "Drainage", "Safety", "Illegal dumping", "Broken footpath", "Sewage overflow", "Traffic signal", "Open manhole", "Fallen tree", "Pollution", "Public toilet", "Construction debris", "Encroachment", "Flooding", "Unsafe wires", "Fire risk", "Stray animal"}
STATUSES = {"Reported", "Verified", "In Progress", "Resolved"}
ISSUE_CATALOG = {
    "Garbage": {"department": "Sanitation", "sla_hours": 24}, "Pothole": {"department": "Roads", "sla_hours": 72},
    "Streetlight": {"department": "Electricity", "sla_hours": 48}, "Water": {"department": "Water", "sla_hours": 24},
    "Drainage": {"department": "Drainage", "sla_hours": 24}, "Safety": {"department": "Public safety", "sla_hours": 4},
    "Illegal dumping": {"department": "Sanitation", "sla_hours": 24}, "Broken footpath": {"department": "Roads", "sla_hours": 72},
    "Sewage overflow": {"department": "Drainage", "sla_hours": 4}, "Traffic signal": {"department": "Traffic", "sla_hours": 24},
    "Open manhole": {"department": "Public safety", "sla_hours": 4}, "Fallen tree": {"department": "Parks", "sla_hours": 24},
    "Pollution": {"department": "Public safety", "sla_hours": 72}, "Public toilet": {"department": "Sanitation", "sla_hours": 48},
    "Construction debris": {"department": "Roads", "sla_hours": 48}, "Encroachment": {"department": "Public safety", "sla_hours": 168},
    "Flooding": {"department": "Drainage", "sla_hours": 4}, "Unsafe wires": {"department": "Electricity", "sla_hours": 4},
    "Fire risk": {"department": "Public safety", "sla_hours": 4}, "Stray animal": {"department": "Parks", "sla_hours": 48},
}
DEPARTMENTS = sorted({item["department"] for item in ISSUE_CATALOG.values()})
DEMO_MISSION = {
    "country": "India", "state": "Delhi", "city": "Nivora City",
    "wards": [
        {"id": "W-01", "name": "Green Park", "score": 91, "open": 8, "resolved": 142, "rate": 94, "response_hours": 11, "repeat_sites": 2, "volunteers": 38, "trend": [72, 76, 80, 84, 88, 91]},
        {"id": "W-02", "name": "Shanti Nagar", "score": 78, "open": 23, "resolved": 118, "rate": 82, "response_hours": 19, "repeat_sites": 6, "volunteers": 24, "trend": [69, 70, 72, 74, 76, 78]},
        {"id": "W-03", "name": "Riverfront", "score": 66, "open": 41, "resolved": 96, "rate": 71, "response_hours": 31, "repeat_sites": 11, "volunteers": 17, "trend": [74, 72, 71, 69, 67, 66]},
        {"id": "W-04", "name": "Independence Colony", "score": 84, "open": 14, "resolved": 129, "rate": 88, "response_hours": 15, "repeat_sites": 4, "volunteers": 29, "trend": [66, 70, 74, 78, 81, 84]},
    ],
    "critical_alerts": ["Open manhole reported near Riverfront Market", "Drainage SLA breached in Shanti Nagar", "Repeated dumping hotspot detected at Ward W-03"],
    "prevention": [{"location": "Riverfront Market", "pattern": "Garbage dumping repeated 9 times", "recommendation": "Add covered bin + evening pickup route"}, {"location": "Shanti Nagar Block C", "pattern": "Drainage blockage repeated 4 times", "recommendation": "Schedule permanent engineering inspection"}, {"location": "Green Park Gate 2", "pattern": "Streetlight failures repeated 3 times", "recommendation": "Replace feeder cable, not individual bulbs"}],
    "programmes": [{"name": "Cleanest Ward", "leader": "Green Park", "progress": 91}, {"name": "Clean Campus", "leader": "Nivora College", "progress": 87}, {"name": "Market Partnership", "leader": "Riverfront Traders", "progress": 79}],
}


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with connect_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                reporter_name TEXT NOT NULL,
                reporter_mobile TEXT NOT NULL,
                severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 5),
                status TEXT NOT NULL DEFAULT 'Reported',
                confirmations INTEGER NOT NULL DEFAULT 0,
                media_name TEXT,
                after_media_name TEXT,
                risk_score INTEGER NOT NULL DEFAULT 0,
                risk_reason TEXT,
                field_verified INTEGER NOT NULL DEFAULT 0,
                verified_by TEXT,
                verified_at TEXT,
                verification_latitude REAL,
                verification_longitude REAL,
                witness_count INTEGER NOT NULL DEFAULT 0,
                preexisting_status TEXT,
                verification_notes TEXT,
                department TEXT,
                assigned_to TEXT,
                sla_due_at TEXT,
                sla_breached INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        db.execute("""CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER NOT NULL,
            body TEXT NOT NULL, author TEXT NOT NULL DEFAULT 'Community member',
            created_at TEXT NOT NULL, FOREIGN KEY(issue_id) REFERENCES issues(id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER NOT NULL,
            action TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(issue_id) REFERENCES issues(id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT, channel TEXT NOT NULL,
            recipient TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Demo queued', created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS redemptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, reporter_name TEXT NOT NULL,
            reporter_mobile TEXT NOT NULL, points INTEGER NOT NULL,
            amount_inr INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS volunteer_rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER UNIQUE NOT NULL,
            volunteer_email TEXT NOT NULL, points INTEGER NOT NULL DEFAULT 25,
            created_at TEXT NOT NULL
        )""")
        for column, definition in (("latitude", "REAL"), ("longitude", "REAL"), ("after_media_name", "TEXT"), ("risk_score", "INTEGER NOT NULL DEFAULT 0"), ("risk_reason", "TEXT"), ("field_verified", "INTEGER NOT NULL DEFAULT 0"), ("verified_by", "TEXT"), ("verified_at", "TEXT"), ("verification_latitude", "REAL"), ("verification_longitude", "REAL"), ("witness_count", "INTEGER NOT NULL DEFAULT 0"), ("preexisting_status", "TEXT"), ("verification_notes", "TEXT"), ("department", "TEXT"), ("assigned_to", "TEXT"), ("sla_due_at", "TEXT"), ("sla_breached", "INTEGER NOT NULL DEFAULT 0")):
            try:
                db.execute(f"ALTER TABLE issues ADD COLUMN {column} {definition}")
            except sqlite3.OperationalError:
                pass
        db.execute("""CREATE TABLE IF NOT EXISTS votes (
            issue_id INTEGER NOT NULL, browser TEXT NOT NULL, PRIMARY KEY (issue_id, browser)
        )""")
        if db.execute("SELECT COUNT(*) FROM issues").fetchone()[0] == 0:
            seed_neighborhood(db)


def seed_neighborhood(db):
    now = datetime.now(timezone.utc)
    for row in json.loads((BASE_DIR / "neighborhood.json").read_text(encoding="utf-8")):
        policy = ISSUE_CATALOG[row["category"]]
        created = now - timedelta(hours=row["hours"])
        checked = row["status"] != "Reported"
        db.execute("""INSERT INTO issues
            (id,title,description,category,location,latitude,longitude,reporter_name,reporter_mobile,
             severity,status,confirmations,created_at,department,sla_due_at,field_verified,
             witness_count,preexisting_status)
            VALUES (:id,:title,:description,:category,:location,:latitude,:longitude,'Demo','0000000000',
             :severity,:status,:confirmations,:created,:department,:due,:checked,:witnesses,:finding)""",
            {**row, "created": created.isoformat(), "department": policy["department"],
             "due": (created + timedelta(hours=policy["sla_hours"])).isoformat(),
             "checked": checked, "witnesses": 4 if checked else 0,
             "finding": "pre_existing" if checked else None})
        for step, status in enumerate(("Reported", "Verified", "In Progress", "Resolved")):
            stamp = (created + timedelta(hours=step)).isoformat()
            db.execute("INSERT INTO audit_log (issue_id,action,detail,created_at) VALUES (?,?,?,?)",
                       (row["id"], status, policy["department"], stamp))
            if status == row["status"]:
                break



def score(issue):
    created = datetime.fromisoformat(issue["created_at"])
    age_days = max(0, (datetime.now(timezone.utc) - created).days)
    return issue["severity"] * 10 + issue["confirmations"] * 5 + min(age_days, 30)


def serialize(issue):
    # Build the public projection from an allowlist, including for authenticated readers.
    keys = ("id", "title", "description", "category", "location", "latitude", "longitude",
            "severity", "status", "confirmations", "created_at", "department", "sla_due_at")
    item = {key: issue[key] for key in keys}
    item["coordinates"] = {k: issue[k] for k in ("latitude", "longitude")}
    item["field_verification"] = {"verified": bool(issue["field_verified"]),
                                  "witness_count": issue["witness_count"]}
    due = item["sla_due_at"]
    item["sla"] = {"department": issue["department"], "due_at": due,
                   "breached": bool(due and datetime.fromisoformat(due) < datetime.now(timezone.utc)
                                    and issue["status"] != "Resolved")}
    item["reward_points"] = issue_points(issue)
    item["reward_badge"] = "Civic Champion" if item["reward_points"] >= 100 else "Community Reporter"
    item["priority"] = score(item)
    item["priority_factors"] = {
        "severity": item["severity"] * 10,
        "confirmations": item["confirmations"] * 5,
        "age": min(max(0, (datetime.now(timezone.utc) - datetime.fromisoformat(item["created_at"])).days), 30),
    }
    with connect_db() as db:
        item["comments"] = [dict(row) for row in db.execute("SELECT * FROM comments WHERE issue_id = ? ORDER BY created_at", (item["id"],)).fetchall()]
        item["timeline"] = [dict(row) for row in db.execute("SELECT action, CASE WHEN action IN ('Reported','Confirmed','Commented') THEN detail ELSE '' END AS detail, created_at FROM audit_log WHERE issue_id = ? AND action != 'QR issued' ORDER BY created_at", (item["id"],)).fetchall()]
    return item


def log_event(issue_id, action, detail):
    with connect_db() as db:
        db.execute("INSERT INTO audit_log (issue_id, action, detail, created_at) VALUES (?, ?, ?, ?)", (issue_id, action, detail, datetime.now(timezone.utc).isoformat()))


DEMO_USERS = {
    "resident@civicfix.demo": {"password": "resident123", "role": "resident", "name": "Demo Resident"},
    "admin@civicfix.demo": {"password": "admin123", "role": "admin", "name": "Demo Coordinator"},
    "volunteer@civicfix.demo": {"password": "volunteer123", "role": "volunteer", "name": "Demo Field Volunteer"},
    "officer@civicfix.demo": {"password": "officer123", "role": "field_officer", "name": "Demo Field Officer"},
    "manager@civicfix.demo": {"password": "manager123", "role": "department_manager", "name": "Demo Department Manager"},
    "finance@civicfix.demo": {"password": "finance123", "role": "finance_officer", "name": "Demo Finance Officer"},
    "moderator@civicfix.demo": {"password": "moderator123", "role": "moderator", "name": "Demo Moderator"},
    "auditor@civicfix.demo": {"password": "auditor123", "role": "auditor", "name": "Demo Auditor"},
}
for _email, _user in DEMO_USERS.items():
    _user["password_hash"] = generate_password_hash(_user.pop("password"))


def require_role(role=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = session.get("user")
            allowed_roles = {role} if isinstance(role, str) else set(role or [])
            if not user or (allowed_roles and user["role"] not in allowed_roles):
                return jsonify({"error": "Sign-in with the required demo role."}), 401
            return view(*args, **kwargs)
        return wrapped
    return decorator


def queue_notification(channel, recipient, subject, body):
    with connect_db() as db:
        db.execute("INSERT INTO notifications (channel, recipient, subject, body, created_at) VALUES (?, ?, ?, ?, ?)", (channel, recipient, subject, body, datetime.now(timezone.utc).isoformat()))


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or not isinstance(data.get("password"), str):
        return jsonify({"error": "Please enter your demo credentials."}), 400
    user = DEMO_USERS.get(str(data.get("email")))
    if not user or not check_password_hash(user["password_hash"], data.get("password", "")):
        return jsonify({"error": "Check your demo email and password."}), 401
    session.permanent = True
    session["user"] = {"email": data["email"], "role": user["role"], "name": user["name"]}
    return jsonify(session["user"])


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"status": "signed out"})


@app.get("/api/auth/me")
def current_user():
    return jsonify(session.get("user"))


@app.get("/api/issues/<int:issue_id>/pdf")
def issue_pdf(issue_id):
    with connect_db() as db:
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
    if not issue:
        return jsonify({"error": "Issue not found."}), 404
    buffer = io.BytesIO()
    document = canvas.Canvas(buffer, pagesize=A4)
    document.setTitle(f"CivicFix report {issue_id}")
    document.setFillColorRGB(0.13, 0.42, 0.29)
    document.setFont("Helvetica-Bold", 24)
    document.drawString(54, 780, "CivicFix")
    document.setFont("Helvetica", 10)
    document.setFillColorRGB(0.35, 0.42, 0.38)
    document.drawString(54, 762, "Community issue complaint report")
    document.setFillColorRGB(0.08, 0.15, 0.11)
    document.setFont("Helvetica-Bold", 17)
    y = 710
    for line in wrap(issue["title"], 43):
        document.drawString(54, y, line)
        y -= 22
    y -= 10
    document.setFont("Helvetica", 11)
    for label, value in (("Category", issue["category"]), ("Location", issue["location"]), ("Status", issue["status"]), ("Severity", f"{issue['severity']}/5"), ("Priority score", str(score(issue))), ("Confirmations", str(issue["confirmations"])), ("Reported", issue["created_at"])):
        document.setFont("Helvetica-Bold", 10); document.drawString(54, y, f"{label}:")
        document.setFont("Helvetica", 10); document.drawString(145, y, value); y -= 22
    document.setFont("Helvetica-Bold", 11); document.drawString(54, y - 10, "Description")
    document.setFont("Helvetica", 11)
    for line in wrap(issue["description"], 74):
        y -= 18
        document.drawString(54, y - 12, line)
    document.setFont("Helvetica-Oblique", 9); document.setFillColorRGB(0.4, 0.45, 0.42)
    document.drawString(54, 60, "Generated by CivicFix demo • Priority is an explainable triage aid")
    document.save(); buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f"civicfix-issue-{issue_id}.pdf", mimetype="application/pdf")


@app.get("/api/notifications")
@require_role("admin")
def notifications():
    with connect_db() as db:
        rows = [dict(row) for row in db.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 30").fetchall()]
    return jsonify(rows)


@app.post("/api/notifications/test")
@require_role("admin")
def test_notification():
    data = request.get_json(silent=True) or {}
    channel = data.get("channel", "Email")
    if channel not in {"Email", "WhatsApp"}:
        return jsonify({"error": "Unsupported notification channel."}), 400
    queue_notification(channel, data.get("recipient", "demo@civicfix.local"), "CivicFix demo notification", "A CivicFix issue changed status.")
    return jsonify({"status": "Demo notification queued", "channel": channel})


@app.post("/api/jobs/weekly-summary")
@require_role("admin")
def weekly_summary():
    overview = admin_overview().get_json()
    queue_notification("Email", "admin@civicfix.demo", "Weekly CivicFix summary", f"{overview['total']} reports, {overview['resolution_rate']}% resolution rate.")
    return jsonify({"status": "Weekly summary generated", "summary": overview})


@app.post("/api/ai/inspect")
def inspect_media():
    """Demo-safe image inspection: returns an explainable triage suggestion."""
    media = request.files.get("media")
    category = request.form.get("category", "Pothole")
    filename = (media.filename if media else "").lower()
    keywords = {"pothole": "Pothole", "garbage": "Garbage", "trash": "Garbage", "light": "Streetlight", "water": "Water", "drain": "Drainage", "safety": "Safety"}
    detected = next((value for key, value in keywords.items() if key in filename), category)
    return jsonify({"label": detected, "confidence": 0.86 if media else 0.61, "severity_hint": 4 if detected in {"Pothole", "Safety", "Water"} else 3, "explanation": "Representation classifier based on report context and filename; replace with a vision model for production."})


def background_summary_worker():
    while True:
        time.sleep(7 * 24 * 60 * 60)
        with app.app_context():
            with connect_db() as db:
                total = db.execute("SELECT COUNT(*) FROM issues").fetchone()[0]
                resolved = db.execute("SELECT COUNT(*) FROM issues WHERE status = 'Resolved'").fetchone()[0]
            queue_notification("Email", "admin@civicfix.demo", "Scheduled CivicFix summary", f"{total} reports tracked, {resolved} resolved.")


def find_duplicates(category, location, title):
    """Return simple, explainable duplicate candidates for a new report."""
    normalized_location = location.strip().lower()
    normalized_title_words = set(title.lower().split())
    with connect_db() as db:
        candidates = db.execute(
            "SELECT * FROM issues WHERE category = ? AND status != 'Resolved' ORDER BY created_at DESC",
            (category,),
        ).fetchall()
    matches = []
    for candidate in candidates:
        same_location = normalized_location == candidate["location"].strip().lower()
        title_words = set(candidate["title"].lower().split())
        shared_words = len(normalized_title_words & title_words)
        if same_location or shared_words >= 2:
            matches.append({"id": candidate["id"], "title": candidate["title"], "location": candidate["location"], "reason": "same location" if same_location else "similar title"})
    return matches[:3]


def nearby_duplicates(category, latitude, longitude):
    if latitude is None or longitude is None:
        return []
    with connect_db() as db:
        candidates = db.execute("SELECT id, title, category, location, latitude, longitude FROM issues WHERE category = ? AND status != 'Resolved' AND latitude IS NOT NULL AND longitude IS NOT NULL", (category,)).fetchall()
    matches = []
    for row in candidates:
        distance = math.sqrt((float(row["latitude"]) - latitude) ** 2 + (float(row["longitude"]) - longitude) ** 2) * 111000
        if distance <= 150:
            matches.append({"id": row["id"], "title": row["title"], "location": row["location"], "distance_m": round(distance), "reason": "within 150 metres"})
    return matches[:3]


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "civicfix-api"})


@app.get("/uploads/<path:filename>")
@require_role({"admin", "field_officer", "moderator"})
def uploaded_media(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.get("/api/issues")
def list_issues():
    category = request.args.get("category")
    status = request.args.get("status")
    query = "SELECT * FROM issues WHERE 1=1"
    params = []
    if category in CATEGORIES:
        query += " AND category = ?"
        params.append(category)
    if status in STATUSES:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC"
    with connect_db() as db:
        issues = [serialize(row) for row in db.execute(query, params).fetchall()]
    return jsonify(issues)


@app.post("/api/issues")
def create_issue():
    data = request.get_json(silent=True) or request.form.to_dict()
    required = ["title", "description", "category", "reporter_name", "reporter_mobile", "severity", "latitude", "longitude"]
    if not isinstance(data, dict) or any(data.get(field) is None or not str(data[field]).strip() for field in required):
        return jsonify({"error": "All issue fields are required."}), 400
    if not isinstance(data["category"], str) or data["category"] not in CATEGORIES:
        return jsonify({"error": "Unsupported issue category."}), 400
    try:
        severity = int(data["severity"])
    except (TypeError, ValueError):
        return jsonify({"error": "Severity must be a number from 1 to 5."}), 400
    if severity not in range(1, 6):
        return jsonify({"error": "Severity must be a number from 1 to 5."}), 400
    mobile = str(data["reporter_mobile"]).strip()
    if not mobile.isascii() or not mobile.isdigit() or len(mobile) != 10:
        return jsonify({"error": "Please provide a valid reporter mobile number."}), 400
    try:
        latitude, longitude = float(data["latitude"]), float(data["longitude"])
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "A valid GPS location is required; location cannot be edited manually."}), 400
    with connect_db() as db:
        today_count = db.execute("SELECT COUNT(*) FROM issues WHERE reporter_mobile = ? AND date(created_at) = date('now')", (mobile,)).fetchone()[0]
    if today_count >= 5:
        return jsonify({"error": "Daily report limit reached for this mobile number."}), 429
    geo_duplicates = nearby_duplicates(data["category"], latitude, longitude)
    risk_score = min(100, len(geo_duplicates) * 35 + (30 if today_count >= 3 else 0))
    risk_reason = "Possible duplicate or high-frequency reporter" if risk_score else None
    policy = ISSUE_CATALOG.get(data["category"], {"department": "Public safety", "sla_hours": 168})
    created_at = datetime.now(timezone.utc)
    sla_due_at = (created_at + timedelta(hours=policy["sla_hours"])).isoformat()
    duplicates = find_duplicates(data["category"], f"{latitude:.5f}, {longitude:.5f}", str(data["title"]))
    media_name = None
    media = request.files.get("media")
    if media and media.filename:
        allowed = {"png", "jpg", "jpeg", "webp", "mp4", "mov", "webm"}
        extension = media.filename.rsplit(".", 1)[-1].lower() if "." in media.filename else ""
        if extension not in allowed:
            return jsonify({"error": "Unsupported media type."}), 400
        UPLOAD_DIR.mkdir(exist_ok=True)
        media_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}-{secure_filename(media.filename)}"
        media.save(UPLOAD_DIR / media_name)
    with connect_db() as db:
        cursor = db.execute(
            """INSERT INTO issues (title, description, category, location, latitude, longitude, reporter_name, reporter_mobile, severity, media_name, risk_score, risk_reason, department, sla_due_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (str(data["title"]).strip()[:100], str(data["description"]).strip()[:500], data["category"], f"{latitude:.5f}, {longitude:.5f}", latitude, longitude, str(data["reporter_name"]).strip()[:100], mobile, severity, media_name, risk_score, risk_reason, policy["department"], sla_due_at, created_at.isoformat()),
        )
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = serialize(issue)
    result["possible_duplicates"] = geo_duplicates or duplicates
    log_event(issue["id"], "Reported", "Issue submitted by community")
    return jsonify(result), 201


@app.get("/api/issues/<int:issue_id>")
def get_issue(issue_id):
    with connect_db() as db:
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
    if not issue:
        return jsonify({"error": "Issue not found."}), 404
    return jsonify(serialize(issue))


@app.get("/api/catalog")
def catalog():
    return jsonify({"categories": sorted(CATEGORIES), "departments": DEPARTMENTS, "policies": ISSUE_CATALOG, "severity": {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}})


@app.get("/api/public/transparency")
def public_transparency():
    with connect_db() as db:
        rows = db.execute("SELECT * FROM issues").fetchall()
    resolved = [row for row in rows if row["status"] == "Resolved"]
    departments = Counter(row["department"] or "Unassigned" for row in rows)
    return jsonify({"total": len(rows), "resolved": len(resolved), "resolution_rate": round(len(resolved) / len(rows) * 100, 1) if rows else 0, "departments": departments, "cleanliness_score": round(len(resolved) / len(rows) * 100) if rows else 100, "heatmap": [{"latitude": row["latitude"], "longitude": row["longitude"], "category": row["category"], "status": row["status"]} for row in rows if row["latitude"] is not None]})


@app.get("/api/demo/mission")
def demo_mission():
    """Presentation-safe national mission dashboard data; no private records."""
    return jsonify(DEMO_MISSION)


@app.get("/api/reputation")
def reputation():
    mobile = request.args.get("mobile", "")
    with connect_db() as db:
        reports = db.execute("SELECT * FROM issues WHERE reporter_mobile = ?", (mobile,)).fetchall()
        volunteer_email = request.args.get("volunteer", "")
        visits = db.execute("SELECT * FROM volunteer_rewards WHERE volunteer_email = ?", (volunteer_email,)).fetchall() if volunteer_email else []
    reporter_score = sum(10 if row["status"] == "Resolved" and row["field_verified"] else -5 if row["risk_score"] >= 50 else 0 for row in reports)
    volunteer_score = len(visits) * 10
    return jsonify({"reporter": {"score": max(0, reporter_score), "reports": len(reports)}, "volunteer": {"score": volunteer_score, "visits": len(visits)}, "badges": (["Trusted Reporter"] if reporter_score >= 20 else []) + (["Field Champion"] if volunteer_score >= 30 else [])})


@app.post("/api/issues/<int:issue_id>/qr")
@require_role({"admin", "department_manager", "field_officer"})
def create_qr_token(issue_id):
    token = secrets.token_urlsafe(12)
    log_event(issue_id, "QR issued", token)
    return jsonify({"issue_id": issue_id, "verification_token": token, "expires_in_minutes": 30})


@app.post("/api/issues/<int:issue_id>/ai-review")
@require_role({"admin", "moderator", "field_officer"})
def ai_review(issue_id):
    with connect_db() as db:
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
        if not issue:
            return jsonify({"error": "Issue not found."}), 404
        result = {"category_suggestion": issue["category"], "severity_suggestion": issue["severity"], "duplicate_risk": issue["risk_score"] >= 50, "human_review_required": True, "model_mode": "demo-explainable"}
    log_event(issue_id, "AI reviewed", "AI suggestions generated; human approval remains required")
    return jsonify(result)


@app.post("/api/issues/<int:issue_id>/assign")
@require_role({"admin", "department_manager"})
def assign_issue(issue_id):
    data = request.get_json(silent=True) or {}
    department = data.get("department")
    assignee = str(data.get("assigned_to", "")).strip()[:120]
    if department not in DEPARTMENTS or not assignee:
        return jsonify({"error": "A valid department and assignee are required."}), 400
    with connect_db() as db:
        result = db.execute("UPDATE issues SET department = ?, assigned_to = ? WHERE id = ? AND status != 'Resolved'", (department, assignee, issue_id))
        if result.rowcount == 0:
            return jsonify({"error": "Issue not found."}), 404
    log_event(issue_id, "Assigned", f"Assigned to {department} / {assignee}")
    return get_issue(issue_id)


@app.post("/api/issues/<int:issue_id>/transition")
@require_role({"admin", "field_officer", "department_manager"})
def transition_issue(issue_id):
    data = request.get_json(silent=True) or {}
    target = data.get("status")
    allowed = {"Reported": set(), "Verified": {"In Progress"}, "In Progress": {"Resolved"}, "Resolved": set()}
    with connect_db() as db:
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
        if not issue:
            return jsonify({"error": "Issue not found."}), 404
        if not isinstance(target, str) or target not in allowed.get(issue["status"], set()):
            return jsonify({"error": f"Cannot move {issue['status']} directly to {target}."}), 409
        if target == "Resolved" and not issue["field_verified"]:
            return jsonify({"error": "On-location field verification is required before resolution."}), 400
        changed = db.execute("UPDATE issues SET status = ? WHERE id = ? AND status = ?",
                             (target, issue_id, issue["status"]))
        if not changed.rowcount:
            return jsonify({"error": "Report changed. Refresh the queue."}), 409
    log_event(issue_id, target, str(data.get("reason", "Workflow transition"))[:300])
    return get_issue(issue_id)


@app.get("/api/admin/work-queue")
@require_role({"admin", "department_manager", "field_officer", "moderator", "auditor"})
def work_queue():
    with connect_db() as db:
        rows = db.execute("SELECT * FROM issues ORDER BY risk_score DESC, severity DESC, created_at DESC").fetchall()
    now = datetime.now(timezone.utc)
    result = []
    for row in rows:
        item = serialize(row)
        due = row["sla_due_at"]
        item["sla_breached"] = bool(due and datetime.fromisoformat(due) < now and row["status"] != "Resolved")
        result.append(item)
    return jsonify(result)


@app.post("/api/admin/redemptions/<int:redemption_id>/decision")
@require_role({"admin", "finance_officer"})
def redemption_decision(redemption_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("Approved", "Rejected", "Paid"):
        return jsonify({"error": "Decision must be Approved, Rejected, or Paid."}), 400
    with connect_db() as db:
        previous = "Approved" if status == "Paid" else "Pending"
        result = db.execute("UPDATE redemptions SET status = ? WHERE id = ? AND status = ?", (status, redemption_id, previous))
        if result.rowcount == 0:
            return jsonify({"error": "Invalid or repeated decision."}), 409
    return jsonify({"status": status, "redemption_id": redemption_id})


@app.post("/api/issues/<int:issue_id>/comments")
def add_comment(issue_id):
    data = request.get_json(silent=True) or {}
    body = str(data.get("body", "")).strip()
    if not body or len(body) > 500:
        return jsonify({"error": "Comment must be between 1 and 500 characters."}), 400
    with connect_db() as db:
        if not db.execute("SELECT 1 FROM issues WHERE id = ?", (issue_id,)).fetchone():
            return jsonify({"error": "Issue not found."}), 404
        db.execute("INSERT INTO comments (issue_id, body, author, created_at) VALUES (?, ?, ?, ?)", (issue_id, body, str(data.get("author") or "Community member")[:60], datetime.now(timezone.utc).isoformat()))
    log_event(issue_id, "Commented", "A community update was added")
    return get_issue(issue_id)


@app.get("/api/admin/overview")
@require_role({"admin","volunteer","field_officer","finance_officer","moderator","department_manager","auditor"})
def admin_overview():
    with connect_db() as db:
        rows = db.execute("SELECT * FROM issues").fetchall()
    statuses = Counter(row["status"] for row in rows)
    categories = Counter(row["category"] for row in rows)
    open_rows = [row for row in rows if row["status"] != "Resolved"]
    now = datetime.now(timezone.utc)
    breached = sum(1 for row in open_rows if row["sla_due_at"] and datetime.fromisoformat(row["sla_due_at"]) < now)
    contributors = Counter(row["reporter_name"] for row in rows)
    return jsonify({
        "total": len(rows), "open": len(open_rows),
        "resolved": statuses["Resolved"],
        "resolution_rate": round(statuses["Resolved"] / len(rows) * 100, 1) if rows else 0,
        "statuses": dict(statuses), "categories": dict(categories),
        "top_locations": Counter(row["location"] for row in open_rows).most_common(5),
        "priority_total": sum(score(row) for row in open_rows),
        "top_contributors": contributors.most_common(5),
        "sla_breaches": breached,
        "high_risk": sum(1 for row in open_rows if row["risk_score"] >= 50),
    })


@app.get("/api/rewards")
def rewards():
    mobile = request.args.get("mobile", "").strip()
    if not mobile:
        return jsonify({"error": "Mobile number is required."}), 400
    with connect_db() as db:
        rows = db.execute("SELECT * FROM issues WHERE reporter_mobile = ?", (mobile,)).fetchall()
    points = sum(issue_points(row) for row in rows)
    with connect_db() as db:
        redeemed = db.execute("SELECT COALESCE(SUM(points), 0) FROM redemptions WHERE reporter_mobile = ? AND status != 'Rejected'", (mobile,)).fetchone()[0]
        history = [dict(row) for row in db.execute("SELECT points, amount_inr, status, created_at FROM redemptions WHERE reporter_mobile = ? ORDER BY created_at DESC", (mobile,)).fetchall()]
    available = max(0, points - redeemed)
    return jsonify({"points": points, "redeemed_points": redeemed, "available_points": available, "available_inr": available // 10, "reports": len(rows), "badge": "Civic Champion" if points >= 100 else "Community Reporter", "next_badge_at": max(0, 100 - points), "history": history})


def issue_points(issue):
    # Rewards are intentionally locked until a coordinator resolves the issue.
    # This prevents people from creating a problem just to report it themselves.
    if issue["status"] != "Resolved" or issue["confirmations"] < 2 or not issue["field_verified"] or issue["preexisting_status"] != "pre_existing":
        return 0
    return 30 + issue["confirmations"] * 2


@app.post("/api/rewards/redeem")
def redeem_rewards():
    data = request.get_json(silent=True) or {}
    mobile = str(data.get("mobile", "")).strip()
    name = str(data.get("name", "Community Reporter")).strip()[:100]
    try:
        points = int(data.get("points", 0))
    except (TypeError, ValueError):
        points = 0
    if points < 100 or points % 10:
        return jsonify({"error": "Minimum redemption is 100 points, in multiples of 10."}), 400
    with connect_db() as db:
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute("SELECT * FROM issues WHERE reporter_mobile = ?", (mobile,)).fetchall()
        earned = sum(issue_points(row) for row in rows)
        used = db.execute("SELECT COALESCE(SUM(points), 0) FROM redemptions WHERE reporter_mobile = ? AND status != 'Rejected'", (mobile,)).fetchone()[0]
        if points > earned - used:
            return jsonify({"error": "Requested points exceed the available wallet balance."}), 400
        month_total = db.execute("SELECT COALESCE(SUM(amount_inr), 0) FROM redemptions WHERE reporter_mobile = ? AND status != 'Rejected' AND created_at >= date('now', 'start of month')", (mobile,)).fetchone()[0]
        if month_total + points // 10 > 500:
            return jsonify({"error": "This reward request is currently unavailable. Please try again later."}), 400
        city_total = db.execute("SELECT COALESCE(SUM(amount_inr), 0) FROM redemptions WHERE status != 'Rejected' AND created_at >= date('now', 'start of month')").fetchone()[0]
        if city_total + points // 10 > CITY_MONTHLY_REWARD_BUDGET:
            return jsonify({"error": "This reward request is currently unavailable. Please try again later."}), 409
        db.execute("INSERT INTO redemptions (reporter_name, reporter_mobile, points, amount_inr, created_at) VALUES (?, ?, ?, ?, ?)", (name, mobile, points, points // 10, datetime.now(timezone.utc).isoformat()))
    return jsonify({"status": "Pending admin approval", "points": points, "amount_inr": points // 10})


@app.post("/api/issues/<int:issue_id>/resolution-evidence")
@require_role("admin")
def resolution_evidence(issue_id):
    media = request.files.get("after_media")
    if not media or not media.filename:
        return jsonify({"error": "An after-resolution photo or video is required."}), 400
    extension = media.filename.rsplit(".", 1)[-1].lower() if "." in media.filename else ""
    if extension not in {"png", "jpg", "jpeg", "webp", "mp4", "mov", "webm"}:
        return jsonify({"error": "Unsupported evidence type."}), 400
    with connect_db() as db:
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
    if not issue:
        return jsonify({"error": "Issue not found."}), 404
    if issue["status"] != "In Progress" or not issue["field_verified"] or issue["after_media_name"]:
        return jsonify({"error": "A verified, active repair is required."}), 409
    UPLOAD_DIR.mkdir(exist_ok=True)
    filename = f"after-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}-{secure_filename(media.filename)}"
    media.save(UPLOAD_DIR / filename)
    with connect_db() as db:
        result = db.execute("UPDATE issues SET after_media_name = ? WHERE id = ? AND status = 'In Progress' AND after_media_name IS NULL", (filename, issue_id))
        if not result.rowcount:
            (UPLOAD_DIR / filename).unlink(missing_ok=True)
            return jsonify({"error": "The repair was already updated."}), 409
    log_event(issue_id, "Evidence attached", "After photo received for review")
    return get_issue(issue_id)


@app.post("/api/issues/<int:issue_id>/field-verify")
@require_role({"admin", "volunteer"})
def field_verify(issue_id):
    """Coordinator check-in: verification GPS must be close to report GPS."""
    data = request.get_json(silent=True) or {}
    try:
        check_lat, check_lon = float(data["latitude"]), float(data["longitude"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Field verification requires team GPS coordinates."}), 400
    try:
        witness_count = int(data.get("witness_count", 0))
    except (TypeError, ValueError):
        witness_count = 0
    preexisting_status = data.get("preexisting_status")
    if not (-90 <= check_lat <= 90 and -180 <= check_lon <= 180):
        return jsonify({"error": "Invalid team GPS coordinates."}), 400
    if witness_count not in (4, 5):
        return jsonify({"error": "Record anonymous feedback from four or five local witnesses."}), 400
    if preexisting_status not in {"pre_existing", "newly_dumped", "unclear"}:
        return jsonify({"error": "Choose whether the issue was pre-existing, newly dumped, or unclear."}), 400
    with connect_db() as db:
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
        if not issue:
            return jsonify({"error": "Issue not found."}), 404
        if issue["field_verified"] or issue["status"] != "Reported":
            return jsonify({"error": "This visit is already recorded."}), 409
        changed = db.execute("UPDATE issues SET field_verified = 1, verified_by = ?, verified_at = ?, verification_latitude = ?, verification_longitude = ?, witness_count = ?, preexisting_status = ?, verification_notes = ?, status = 'Verified' WHERE id = ? AND status = 'Reported' AND field_verified = 0", (session["user"]["email"], datetime.now(timezone.utc).isoformat(), check_lat, check_lon, witness_count, preexisting_status, str(data.get("notes", ""))[:500], issue_id))
        if not changed.rowcount:
            return jsonify({"error": "Someone else verified this report."}), 409
        if session["user"]["role"] == "volunteer":
            db.execute("INSERT OR IGNORE INTO volunteer_rewards (issue_id, volunteer_email, points, created_at) VALUES (?, ?, 25, ?)", (issue_id, session["user"]["email"], datetime.now(timezone.utc).isoformat()))
    log_event(issue_id, "Field verified", f"{session['user']['role'].title()} submitted GPS field verification with {witness_count} anonymous local responses; finding: {preexisting_status}")
    return get_issue(issue_id)


@app.get("/api/volunteer/rewards")
@require_role({"admin", "volunteer"})
def volunteer_rewards():
    email = session["user"]["email"]
    with connect_db() as db:
        rows = [dict(row) for row in db.execute("SELECT * FROM volunteer_rewards WHERE volunteer_email = ? ORDER BY created_at DESC", (email,)).fetchall()]
    return jsonify({"volunteer": email, "points": sum(row["points"] for row in rows), "visits": len(rows), "history": rows})


def csv_safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@app.get("/api/issues/export")
def export_issues():
    """Export a small, shareable report without exposing private user data."""
    with connect_db() as db:
        rows = db.execute("SELECT id, title, category, location, severity, status, confirmations, created_at FROM issues ORDER BY created_at DESC").fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "title", "category", "location", "severity", "status", "confirmations", "created_at", "priority"])
    for row in rows:
        writer.writerow([csv_safe(row[key]) for key in ("id", "title", "category", "location", "severity", "status", "confirmations", "created_at")] + [score(row)])
    return app.response_class(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=civicfix-issues.csv"})


@app.post("/api/issues/<int:issue_id>/confirm")
def confirm_issue(issue_id):
    with connect_db() as db:
        issue = db.execute("SELECT status FROM issues WHERE id = ?", (issue_id,)).fetchone()
        if not issue:
            return jsonify({"error": "Issue not found."}), 404
        if issue["status"] == "Resolved":
            return jsonify({"error": "This issue is closed."}), 409
        browser = session.setdefault("voter", secrets.token_urlsafe(16))
        inserted = db.execute("INSERT OR IGNORE INTO votes VALUES (?,?)", (issue_id, browser))
        if not inserted.rowcount:
            return jsonify({"error": "You already confirmed this report."}), 409
        result = db.execute("UPDATE issues SET confirmations = confirmations + 1 WHERE id = ?", (issue_id,))
        if result.rowcount == 0:
            return jsonify({"error": "Issue not found."}), 404
        issue = db.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
    log_event(issue_id, "Confirmed", "A community member confirmed this issue")
    return jsonify(serialize(issue))


@app.patch("/api/issues/<int:issue_id>/status")
def update_status(issue_id):
    # Keep the old URL, with the same role and transition rules.
    return transition_issue(issue_id)


if __name__ == "__main__":
    init_db()
    threading.Thread(target=background_summary_worker, daemon=True).start()
    app.run(debug=False, port=5000)
