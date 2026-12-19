# CivicFix — Codex Evidence Pack

**Challenge:** Build with Codex: One-Month Challenge  
**Project:** CivicFix — Clean Neighborhoods, Better Cities  
**Prepared:** 2026-12-19 13:31 IST  
**Builder:** Shubham Jaju  
**Codex account email:** shubhamjaju03@gmail.com

## Submission details

| Field | Value |
|---|---|
| Project title | CivicFix — Clean Neighborhoods, Better Cities |
| GitHub repository | https://github.com/shubhamjaju03/civicfix-clean-neighborhoods |
| Live URL / runnable release | https://civicfix-clean-neighborhoods.nivora-ledger-shubham.workers.dev |
| Workshop attendance date | To be entered from the workshop registration record |

## Executive summary

CivicFix is a mobile-first, evidence-driven civic operations platform. Citizens report local issues using GPS and live camera evidence. Community members confirm reports, volunteers conduct field verification with local witness feedback, departments receive SLA-controlled work, and rewards are released only after independently verified resolution.

The project is designed as a presentation-ready clean-city mission platform using dummy data. It includes citizen reporting, volunteer workflows, operations dashboards, ward-level mission control, public transparency, rewards, audit trails, and security controls.

## Lifecycle evidence

### 1. Understand

- Identified the problem of civic issues being reported without reliable location, evidence, ownership, or resolution tracking.
- Refined the scope from a generic complaint app into a clean-neighborhood mission platform.
- Added the core principle: a clean city needs prevention, accountability, verified action, and community ownership.
- Identified reward abuse risk and changed rewards from report submission to independently verified resolution.

### 2. Plan

- Selected React for the mobile-first user interface.
- Selected Flask and SQLite for the Python-first API and workflow engine.
- Designed roles for reporter, volunteer, field officer, department manager, finance officer, moderator, city admin, super admin, and auditor.
- Designed the lifecycle: Submitted → Screening → Duplicate check → Community confirmation → Field verification → Assignment → Work started → Evidence review → Resolved → Reward eligibility → Audit closed.

### 3. Build

Implemented:

- React/Vite frontend with responsive mobile UI
- Flask REST API
- SQLite persistence
- GPS-only reporting with read-only location field
- Live rear-camera evidence capture
- Photo/video storage
- Leaflet/OpenStreetMap map
- Google Maps navigation links
- Explainable priority score
- Radius-based duplicate detection
- Daily mobile-number submission limit
- Suspicious activity/risk score
- Community confirmations and comments
- Field verification with GPS, anonymous local witness count, notes, and authenticity classification
- Before/after evidence workflow
- Controlled status transitions
- Department assignment and SLA policy mapping
- Volunteer points and CivicRewards wallet
- City reward budget and finance approval workflow
- PDF and CSV exports
- Public transparency dashboard
- Dummy national mission/ward command center
- Role-aware operations view
- Offline/PWA shell
- Easy Mode for senior users
- Security response headers, restricted CORS, secure session cookies, upload size limits, and hashed demo passwords

### 4. Test

Backend test command:

```powershell
python -m pytest -q
```

Latest result:

```text
5 passed
```

Frontend build command:

```powershell
cd frontend
npm.cmd run build
```

Latest result:

```text
Vite production build successful
```

The integration test covers a dummy end-to-end flow:

```text
Reporter creates issue
→ Volunteer logs in
→ Volunteer field-verifies with four local witnesses
→ Community confirms issue twice
→ Field officer transitions issue through controlled states
→ Resolved issue becomes reward eligible
```

### 5. Review

Review decisions made during the project:

- Rewards are not granted for merely submitting a report.
- AI is an assistant and cannot make final approval decisions.
- Field verification requires human evidence and local feedback.
- Reporter mobile numbers and private notes are not part of public transparency data.
- Volunteers cannot approve their own rewards.
- Status changes are restricted and audit logged.
- GPS is captured by the browser and cannot be manually edited in the reporting form.
- External payment, WhatsApp, SMS, and AI providers are represented in safe demo mode without real credentials.

### 6. Document

Project documentation created:

- `README.md`
- `AGENTS.md`
- This evidence pack
- Backend requirements file
- Automated API tests
- Demo role credentials
- Local setup instructions

### 7. Ship

The project has a runnable local release:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python backend/app.py

cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`  
API: `http://localhost:5000`

### 8. Automate

Implemented or prepared automation:

- PWA service worker shell
- Scheduled weekly summary worker
- SLA due-date calculation
- Automatic risk and duplicate scoring
- Automatic department mapping
- Automatic reward eligibility calculation
- Production frontend build command
- Repeatable backend test suite

## Codex capabilities demonstrated

| Capability | Evidence in project |
|---|---|
| Understand | Problem framing, abuse analysis, clean-city mission positioning |
| Plan | Architecture, role model, lifecycle and reward policy |
| Build | React UI, Flask API, SQLite schema, PWA, maps, uploads |
| Test | Pytest API and workflow tests, Vite production build |
| Review | Security, privacy, anti-fraud and human-in-the-loop decisions |
| Document | README, AGENTS.md, this evidence pack |
| Ship | Runnable local release and production frontend bundle |
| Automate | SLA calculations, scheduled summaries, service worker, tests |
| UI design | Civic visual system, responsive layout, Easy Mode, admin mission control |
| Data modeling | Issues, comments, audit logs, rewards, notifications, volunteer rewards |
| Security hardening | Secure cookies, restricted CORS, headers, role gates, validation, size limits |

## Models, time, effort, and token disclosure

The exact per-message model identifier, wall-clock timestamps for every chat turn, hidden reasoning effort, and token counts are not exposed to the project workspace or local files. This pack therefore does not invent those values.

Known runtime disclosure:

- Assistant runtime: Codex, GPT-5-based environment
- Exact deployment/model ID: Not exposed
- Exact token count per message: Not exposed
- Exact hidden effort/reasoning trace: Not exposed
- Exact timestamp for every individual chat turn: Not exposed
- Evidence source used here: conversation instructions, generated source files, test output, and build output

## Demo roles

These are dummy-only credentials for the presentation environment and must not be used in production:

```text
Admin:              admin@civicfix.demo / admin123
Volunteer:          volunteer@civicfix.demo / volunteer123
Field Officer:      officer@civicfix.demo / officer123
Department Manager: manager@civicfix.demo / manager123
Finance Officer:    finance@civicfix.demo / finance123
Moderator:          moderator@civicfix.demo / moderator123
Auditor:            auditor@civicfix.demo / auditor123
```

## Known demo limitations

- SMS, WhatsApp, email delivery, and UPI payouts are mock/demo workflows.
- AI image classification is an explainable demo endpoint, not a trained production vision model.
- Dummy ward and city metrics are presentation data, not official government statistics.
- Production deployment still requires secret management, HTTPS, database backups, monitoring, penetration testing, real provider credentials, and legal/compliance review.

## Repository evidence map

- Backend: `backend/app.py`
- Tests: `tests/test_api.py`
- Frontend: `frontend/src/main.jsx`
- Styles: `frontend/src/styles.css`, `frontend/src/form.css`, `frontend/src/map.css`
- Agent instructions: `AGENTS.md`
- Setup/documentation: `README.md`

