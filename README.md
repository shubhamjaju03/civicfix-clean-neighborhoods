# CivicFix

**Clean Neighborhoods, Better Cities**

A mobile-first civic reporting demo for the Build with Codex challenge. Residents can report a problem without signing in, find nearby reports, follow repairs and see why an issue has a particular priority.

[Open the demo](https://civicfix-clean-neighborhoods.nivora-ledger-shubham.workers.dev/) · [Public evidence](CivicFix_Codex_Evidence_Pack.md)

## Try the demo

1. Open **Report an issue**, select **Try a sample report** and submit. The report gets an ID and a printable timeline.
2. On the issue board, open **Safety** and inspect **Open manhole near the crossing** (CF-0003). Check its map location and score.
3. Use **Sign in** and expand **View demo accounts**. As the volunteer, open CF-0003, simulate check-in, choose four witnesses and a pre-existing finding. Record verification.
4. Sign out and sign in as the officer. Open CF-0003, enter a reason, start work, enter a closing reason and mark it resolved. Observe the timeline and 40 eligible points with the original five confirmations.
5. Explore **Public impact**, then compare wards in **Mission control**. Use **Reset demo** in the footer to start again.

The hosted experience uses the React production bundle and a Cloudflare Worker. All accounts, sample balances, location names and statistics are fictional. The browser stores a private copy of the board, sessions and practice actions in local storage. A reset clears that copy. Changes are visible in this browser only. Seed links work on another device with their original state. The Worker serves fixtures and previews. It has no shared writable database. Hosted staff roles simulate permissions in the client. Use only dummy text. The sample wallet and citywide statistics are independent examples. The demo never sends money or dispatches a real city team.

## Run the Python version

Use Python 3.12 and Node.js 24. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python backend/app.py
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies the API to Flask on port 5000. SQLite seeds a new database once. Existing databases retain their records. Use dummy contact details. GPS and camera require browser permission and a secure context such as localhost or HTTPS. A draft saves title, description, category and severity on this device. It excludes photos, contacts and coordinates. Submit manually after reconnecting.

Flask uses a generated signing key by default. Provide a private stable CIVICFIX_SECRET_KEY through the environment to keep seven-day sessions across restarts. Use CIVICFIX_HTTPS=1 behind HTTPS. Local roles enforce workflow rules on the server. The status path is Reported, Verified, In Progress, Resolved. A field visit records four or five witnesses. Eligibility requires resolution, a pre-existing finding and at least two confirmations. Session-level vote limits are a demonstration safeguard. Additional identity verification, deployment hardening and privacy review would be needed for municipal use.

Priority adds 10 points per severity level, five per confirmation and one per day since reporting up to 30 days. This is a triage score. It can exceed 100. External messaging, image classification and financial settlement are simulated.

## Verification

```powershell
python -m pytest -q
node --test tests/scenario.test.mjs
npm --prefix frontend ci
npm --prefix frontend run build
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

The browser check starts a loopback preview of the bundled Worker and UI. It tests Chromium at five viewport widths and blocks third-party tile requests. To inspect the built app yourself, run `node tests/preview.mjs` and open the printed URL. The GitHub Actions workflow repeats these checks on pushes and pull requests.

The production build uses the sandbox by default. Use the development server for the full Flask workflows. Keep the browser transcript, generated submission PDF, uploaded photos, local database and credentials out of version control.
