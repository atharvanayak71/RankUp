# Changelog

All notable changes to the RankUp project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Phase 2B — Authentication & User Accounts (Backend)** (2026-12-15):
  - Fixed aptitude seed taxonomy in `backend/scripts/seed.py` by adding missing `Simple and Compound Interest` and `Puzzles` subtopics (26 total categories: 3 parents + 23 subtopics).
  - Extended `core/config.py` with `COOKIE_SECURE`, `COOKIE_SAMESITE`, `REGISTRATION_ENABLED`, `TRUST_PROXY_HEADERS`, configurable rate-limit settings, and 32-char minimum `JWT_SECRET` enforcement.
  - Added sliding-window in-memory rate limiter (`core/rate_limit.py`) with `Retry-After` headers and `TRUST_PROXY_HEADERS` IP handling.
  - Implemented Argon2id hashing (`m=65536, t=3, p=1`) with `check_needs_rehash` upgrades, dummy verification on unknown/inactive/deleted logins, 10–128 char password policy, username/email local-part check, and built-in 200-password denylist (`services/auth/common_passwords_200.txt`).
  - Implemented fixed-`HS256` JWT access tokens, SHA-256 hashed `rankup_refresh` `HttpOnly` cookies, single-transaction `SELECT ... FOR UPDATE` refresh rotation with family-wide reuse revocation (`token.reuse_detected` audit logs), and `X-Requested-With: rankup` + `Origin` CSRF checks.
  - Implemented `/api/v1/auth/*` (`register`, `login`, `refresh`, `logout`, `change-password`), `/api/v1/users/*` (`GET/PATCH/DELETE /me`, `GET /{user_id}`), `/api/v1/admin/ping`, and `scripts/make_admin.py`.
  - Added real-DB tests in `backend/tests/test_auth_and_users.py` covering concurrency, token abuse, CSRF, RBAC, rate limits, anonymization, and OpenAPI secret safety; updated `API_CONTRACTS.md`, `DECISION_LOG.md`, `SECURITY.md`, `.env.example`, and `README.md`.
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
