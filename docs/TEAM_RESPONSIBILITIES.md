# Team Responsibilities & Git Workflow

> **Notice**: All role assignments below are **PROVISIONAL** for Phase 0 and may be rebalanced by team consensus before Phase 1 starts.

---

## 1. Team Ownership (4 Developers — PROVISIONAL)

| Developer | Primary Domain (PROVISIONAL) | Owned Modules / Areas |
| :--- | :--- | :--- |
| **Developer 1** | **Backend Core & Auth** | FastAPI app bootstrap, config/env loading, `auth` module (Argon2, JWT, refresh cookies, family revocation, Phase 2b email flows), `users` module, RBAC dependencies, CORS, rate limiting, security middleware. |
| **Developer 2** | **Database & Content** | PostgreSQL schema & Alembic migrations, `problems` / `topics` / `languages` / `bookmarks`, `aptitude` & `placement_tracks`, problem/aptitude seed scripts, `user_stats` & `daily_activity` reconciliation, `admin` CRUD endpoints. |
| **Developer 3** | **Frontend (React + Vite)** | React Router layout, Tailwind design system, `AuthContext` (in-memory JWT) + Axios refresh interceptor, Monaco Editor integration, Recharts visualizations, problem/submission/leaderboard/contest/aptitude pages. |
| **Developer 4** | **Judge0 & Submissions** | `integrations/` (`CodeExecutorInterface` + `Judge0Client`), `submissions` (`run`, `submit`, polling, `submission_test_results`), background judging tasks, stuck-submission cleanup job, `contests` timing & `ratings` engine. |

---

## 2. Single-Owner Rule for Shared Files

To prevent merge conflicts and accidental overwrites, every shared file has **one designated owner** responsible for reviewing and merging updates to it:

| Shared File / Directory | Designated Owner (PROVISIONAL) | Coordination Rule |
| :--- | :--- | :--- |
| `README.md`, `CHANGELOG.md`, `docs/DEVELOPMENT_ROADMAP.md` | **Developer 1** | Updated at milestone boundaries or major structural changes. |
| `docs/DECISION_LOG.md`, `docs/SECURITY.md` | **Developer 1** | Any team member can propose changes via PR; Owner approves merge. |
| `docs/DATABASE_SCHEMA.md` & `backend/alembic/versions/` | **Developer 2** | Coordinate migration sequence numbers before opening PRs to avoid Alembic head conflicts. |
| `docs/API_CONTRACTS.md` | **Developer 1** (Backend) + **Developer 3** (Frontend) sign-off | **Must be approved before parallel work starts on a module.** |
| `.env.example`, `.gitignore` | **Developer 1** | Any new env var requires a PR updating `.env.example` and `SECURITY.md`. |
| `backend/app/main.py` & `backend/requirements.txt` / `pyproject.toml` | **Developer 1** | Feature PRs register routers cleanly; avoid unrelated edits. |
| `frontend/package.json` & `frontend/src/App.jsx` | **Developer 3** | New frontend packages or top-level routes reviewed by Developer 3. |

---

## 3. GitHub Branching & Pull Request Workflow

1. **Protected `main` branch**:
   - Represents verified, deployable releases.
   - **No direct pushes to `main`.**
   - Only receives merges from `develop` (or approved hotfix PRs) with passing checks.
2. **`develop` integration branch**:
   - Default target for all feature Pull Requests.
   - Kept green at all times; broken code on `develop` blocks everyone.
3. **`feature/*` branches**:
   - Always branch from up-to-date `develop`:
     - `feature/auth-jwt-refresh`
     - `feature/problems-catalog-api`
     - `feature/judge0-submission-worker`
     - `feature/ui-problem-editor`
4. **Pull Requests & Code Review**:
   - Every change enters `develop` via a Pull Request.
   - Requires **at least 1 peer review approval** from another team member before merge.
   - PRs touching database schemas, auth, or Judge0 must check off relevant items in `docs/SECURITY.md`.
5. **Contract-First Parallel Work**:
   - Before Developer 3 builds UI screens and Developers 1/2/4 build endpoints in parallel, the exact request/response schemas and status codes in `docs/API_CONTRACTS.md` must be agreed upon and merged into `develop`.
