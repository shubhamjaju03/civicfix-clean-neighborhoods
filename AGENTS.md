# CivicFix Agent Guide

## Project

CivicFix is a React + Flask civic issue reporting MVP for a campus or neighborhood.

## Structure

- `backend/` — Flask REST API and SQLite persistence
- `frontend/` — React/Vite client
- `tests/` — backend API tests

## Development

Run the API with `python backend/app.py` and the client with `npm install && npm run dev` from `frontend/`.

Keep priority scoring explainable, validate all user input, and never commit real personal data, credentials, or uploaded images.
