# Changelog

All notable changes to the RankUp project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Phase 1 — Project Setup (Local)** (2026-12-09):
  - Created Python virtual environment (`backend/venv/`, git-ignored) and pinned `backend/requirements.txt`.
  - Scaffolded FastAPI modular monolith under `backend/app/` (`api/v1/`, `core/`, `models/`, `schemas/`, `services/`, `repositories/`, `integrations/`, `workers/`, `utils/`) with module placeholder packages.
  - Added fail-fast `pydantic-settings` config (`core/config.py`), SQLAlchemy 2.x + `psycopg` v3 pooling (`core/database.py`), secret-redacting JSON logging (`core/logging.py`), and standard error envelope handlers (`core/errors.py`).
  - Added `GET /api/v1/health` and `GET /api/v1/health/db`, restricted CORS middleware, initialized Alembic in `backend/migrations/`, and added `backend/tests/`.
  - Initialized Vite + React (JS) frontend (`frontend/`) with Tailwind CSS v4, dark-first CSS design tokens (`src/styles/tokens.css`), Axios `apiClient`, `healthService`, and `StatusPage` at `"/"`.
  - Updated `README.md` with local setup instructions and recorded Phase 1 decisions in `docs/DECISION_LOG.md`.
- **Phase 0 — Documentation & Repository Scaffold** (2026-12-09):
  - Created initial directory scaffold (`frontend/`, `backend/`, `docs/architecture/`, `docs/database/`, `docs/api/`, `docs/development/`).
  - Added `.gitignore` and `.env.example` (placeholder keys only).
  - Added `README.md` and `CHANGELOG.md`.
  - Authored `docs/DECISION_LOG.md`, `docs/DATABASE_SCHEMA.md`, `docs/API_CONTRACTS.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/TEAM_RESPONSIBILITIES.md`, and `docs/DEVELOPMENT_ROADMAP.md`.
