# CivicFix | Codex evidence pack

**Clean Neighborhoods, Better Cities**

Shubham Jaju · Build with Codex · 19 December 2026

[Open the Cloudflare demo](https://civicfix-clean-neighborhoods.nivora-ledger-shubham.workers.dev/) · [Review the tested release](https://github.com/shubhamjaju03/civicfix-clean-neighborhoods/commit/78ad3c0) · [Run the project](README.md)

## What the demonstration proves

In a fresh browser, open Safety and inspect CF-0003. Five confirmations and severity five give the newly reported hazard a score of 75. A volunteer records a simulated GPS check-in and a finding from four or five local witnesses. A field officer starts work and marks the repair resolved. For a pre-existing finding, the report now shows 40 eligible points. The demo transfers no real money.

## The eight challenge stages

| Stage | Contribution | Evidence |
| --- | --- | --- |
| Understand | The builder identified the risk of staged waste. Codex helped separate eligibility from submission. | [Reward rules](backend/app.py) |
| Plan | The builder chose React, Python and a fictional presentation environment. Codex mapped responsibilities for residents, volunteers and officers. | [Project guide](AGENTS.md) |
| Build | Codex implemented issue routing, browser history, report forms, map markers, timelines, dashboards and the Python API. | [Client](frontend/src/main.jsx), [screens](frontend/src/Pages.jsx), [API](backend/app.py) |
| Test | Seven Python checks, three JavaScript checks and browser tests passed on the release. | [API tests](tests/test_api.py), [scenario tests](tests/scenario.test.mjs), [browser checks](tests/browser_smoke.py) |
| Review | Public issue responses use an allowlist. The legacy status URL follows the same workflow permissions. A responsive screenshot review led to two layout fixes. | [Release diff](https://github.com/shubhamjaju03/civicfix-clean-neighborhoods/commit/cbd4c25) |
| Document | Setup, demonstration instructions, architecture and limitations are included. | [README](README.md) |
| Ship | GitHub stores the source. The live project runs on Cloudflare Workers with a Vite production bundle. | [Deployment configuration](wrangler.jsonc) |
| Automate | A CI workflow defines repeatable push and pull request checks. A local Flask background task queues weekly summaries. | [Workflow](.github/workflows/check.yml) |

## Verification and scope

The local Worker preview and deployed Cloudflare URL both passed scripted Chromium checks. Those covered five viewport widths, direct links for six categories, map markers, Back and Forward, a sample report, a comment surviving reload, a saved offline draft, public statistics, rewards, all seven staff logins, a volunteer and officer handoff and a CSV download. The tests isolated the app from external map tiles and used sample GPS. Physical camera operation, live navigation, actual delivery providers and real payment processing were outside those checks.

The public demo is isolated to each browser. Its dashboards and sample wallet use fictional data. The local Flask setup includes SQLite persistence and server-side controls. Neither environment is ready for real personal data or municipal deployment.

## Models and provenance

The project session records gpt-5.6-luna with medium effort and gpt-6.3-astra with ultra effort. Codex assisted with requirements, architecture, code edits, API testing, browser testing, deployment, Git history and PDF generation. The private submission copy includes the timestamped conversation and token accounting. Personal chat records are excluded from this public repository.

