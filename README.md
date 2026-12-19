# CivicFix

Transparent community reporting for potholes, broken lights, garbage, and water issues.

CivicFix is a focused React + Flask MVP. Residents submit a problem, neighbors confirm it, and an explainable score helps a coordinator decide what needs attention first.

## Included in the current build

- Citizen reporting with severity, anonymous mode, GPS capture, and image/video upload
- Explainable priority scoring and duplicate-report suggestions
- Community confirmations, comments, status timeline, and audit history
- Responsive citizen UI with dark mode, map/list mode, filters, and issue details
- Operations dashboard with resolution rate, status breakdown, location hotspots, and CSV export
- Flask validation, SQLite persistence, REST endpoints, media serving, and automated tests
- OpenStreetMap/Leaflet map, generated PDF complaint receipts, demo notification queue, role-based demo auth, installable PWA shell, scheduled summary worker, and explainable AI inspection endpoint

## Demo accounts

- Resident: `resident@civicfix.demo` / `resident123`
- Coordinator: `admin@civicfix.demo` / `admin123`
- Volunteer: `volunteer@civicfix.demo` / `volunteer123`

These are intentionally demo-only credentials and must be replaced before production use.

## Reward integrity

Rewards are not granted for submitting a report. A report must be independently resolved by a coordinator and receive at least two community confirmations before it contributes points. This reduces incentives to create or move waste just to earn money. Reward requests are subject to verification, fair-use controls, and the city's available programme budget.

## Run locally

### API

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python backend/app.py
```

The API runs at `http://localhost:5000`.

## Live demo

Cloudflare demo: https://civicfix-clean-neighborhoods.nivora-ledger-shubham.workers.dev

The live demo uses presentation-safe dummy data and a Cloudflare edge API. The local runnable release uses the full React + Flask implementation described above.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` and proxies `/api` to Flask.

## Priority score

Each report displays its score and the factors behind it:

`severity (1–5) × 10 + confirmations × 5 + age in days (capped at 30)`

This is a triage aid, not an official government decision or emergency service.

## Roadmap

- Add authenticated coordinator accounts
- Add image upload and moderation
- Add duplicate detection using geospatial distance
- Add OpenStreetMap/Leaflet map view
- Deploy the API and frontend with CI tests
