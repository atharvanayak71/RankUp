# Changelog

All notable changes to the RankUp project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Phase 2A — Database Models, Migration, Seed & DB Tests** (2026-12-10):
  - Updated `docs/DATABASE_SCHEMA.md`, `docs/DECISION_LOG.md`, `docs/ARCHITECTURE.md`, and `docs/API_CONTRACTS.md` with schema amendments S1–S10, Supabase pooler/IPv6 notes, and `/api/v1/health` update.
  - Added root `.gitattributes` (`* text=auto`) and updated `.env.example` with optional `DIRECT_DATABASE_URL` and `TEST_DATABASE_URL`.
  - Implemented typed SQLAlchemy 2.x models (`backend/app/models/`) across all 6 domain modules (32 tables) with deterministic `naming_convention`, `lazy="raise"`, `varchar` + `CHECK` constraints, and shared `enums.py`.
  - Configured `psycopg` v3 `prepare_threshold=None` for Supabase pooler compatibility, added `DIRECT_DATABASE_URL` support in `migrations/env.py`, and created initial Alembic migration `20261210_0001` with S1–S10 and RLS enabled on all 32 tables.
  - Added idempotent `backend/scripts/seed.py` (21 DSA topics, 3 disabled placeholder languages, 24 aptitude categories, 4 placement tracks).
  - Removed `"environment"` from `GET /api/v1/health`, resolved `TestClient` deprecation warning in `pytest` via `httpx.ASGITransport`, and added `TEST_DATABASE_URL`-isolated DB/constraint/RLS/seed tests.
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
