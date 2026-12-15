# RankUp System Architecture

This document explains how **RankUp** is structured in plain, practical terms so every team member understands how requests flow from the browser to the database and code execution sandbox.

---

## 1. High-Level System Diagram

```mermaid
flowchart LR
    User["Student / Admin Browser"] -->|"HTTPS (React SPA)"| Vercel["Vercel Hosting (Frontend)"]
    User -->|"REST API /api/v1 (JSON + HttpOnly Cookie)"| Render["Render Web Service (FastAPI Monolith)"]
    Render -->|"SQLAlchemy + SSL (TCP)"| Neon["Neon (PostgreSQL DB)"]
    Render -->|"HTTPS + Auth Token (Background Task)"| Judge0["Judge0 Server (Isolated Code Sandbox)"]
    Render -.->|"Phase 2b: Transactional Email"| Email["Email Provider (TBD)"]
```

---

## 2. Core Component Responsibilities

| Component | Technology | Responsibility |
| :--- | :--- | :--- |
| **Frontend** | React + Vite (JS), React Router, Tailwind CSS, Monaco Editor, Recharts, Axios, Lucide React | Renders UI pages, code editor, charts, and polls submission status. Stores the short-lived Access JWT in React memory only and attaches it via Axios interceptors. |
| **Backend** | Python, FastAPI, SQLAlchemy, Pydantic, Alembic | Single **modular monolith** exposing `/api/v1`. Handles authentication, RBAC, problem CRUD, contest timing, scoring, rating math, aptitude tests, and background judging orchestration. |
| **Database** | PostgreSQL on Neon | Persistent relational store for users, problems, test cases, submissions, contest state, ratings, points, streaks, and aptitude data. |
| **Code Sandbox** | Judge0 (separate server) | Compiles and executes untrusted user code inside isolated containers with strict CPU, wall-time, memory, and network limits. Never runs inside FastAPI. |

---

## 3. Backend Layering Pattern

Every backend module follows a clean 4-layer vertical structure so business logic stays testable and separate from HTTP and SQL details:

```mermaid
flowchart TD
    Route["1. Route (FastAPI Router): HTTP parsing, auth dependencies, status codes"] --> Service["2. Service (Business Logic): Rules, transactions, Judge0 orchestration"]
    Service --> Repo["3. Repository (Data Access): SQLAlchemy queries, no HTTP logic"]
    Repo --> Model["4. Model (ORM + DB): SQLAlchemy tables & constraints"]
```

1. **Route (`router.py`)**: Defines the HTTP method and path (e.g., `POST /api/v1/submissions`), validates the request body with Pydantic schemas, runs auth/RBAC dependencies (`get_current_user`, `require_admin`), and calls a service method. It does not write SQL queries.
2. **Service (`service.py`)**: Contains the rules—for example, checking contest deadlines inside a transaction, awarding first-solve practice points, or queuing a Judge0 background task. It coordinates one or more repositories.
3. **Repository (`repository.py`)**: Wraps SQLAlchemy queries (e.g., `get_problem_by_slug`, `create_submission`). Keeps SQL in one place and ensures hidden test cases are excluded from public queries.
4. **Model (`models.py`)**: SQLAlchemy ORM classes mapping directly to PostgreSQL tables managed by Alembic migrations.

---

## 4. Backend Module List (`backend/`)

RankUp is a **modular monolith**—one codebase and one process, organized cleanly by domain:

- `auth`: Registration, login, Argon2 hashing, JWT creation, refresh token rotation/family revocation, logout, (Phase 2b: email verification & password reset).
- `users`: User profile retrieval/update, `user_settings`, public profile stats.
- `problems`: Topic/problem listing, filtering, search, public vs admin schemas, sample vs hidden test cases, language templates, bookmarks.
- `submissions`: Ephemeral `run` endpoint, persistent `submit` endpoint, background judging worker, Judge0 client interface, stuck-submission cleanup job, `submission_test_results`.
- `contests`: Contest creation, registration, timed `contest_attempts`, transactional contest submission timing enforcement, score/penalty calculation, finalization.
- `ratings`: Elo/rating calculation on contest finalization, `rating_history`, rating leaderboard updates.
- `aptitude`: Hierarchical categories, questions, options (hiding `is_correct` until submitted), placement tracks, timed/untimed attempts, scoring.
- `analytics`: Daily activity heatmaps, topic mastery breakdowns, streak calculation, leaderboards.
- `achievements`: Badge definitions (`achievements`) and automated awarding (`user_achievements`).
- `admin`: Admin-only problem/test-case/contest/aptitude management and `audit_logs` inspection.
- `integrations`: External service adapters behind clean Python interfaces (e.g., `CodeExecutorInterface` -> `Judge0Client`, and future `EmailSenderInterface`).

---

## 5. Frontend Structure (`frontend/src/`)

- `components/`: Reusable UI building blocks (buttons, modals, verdict badges, Monaco code editor wrapper, pagination controls, navbar).
- `pages/`: Route-level screens (Login, Register, ProblemList, ProblemSolve, Submissions, Leaderboard, Contests, Aptitude, Profile, Admin).
- `layouts/`: Shared page shells (PublicLayout, AppLayout with sidebar/navbar, AdminLayout).
- `services/`: Axios instance (with in-memory JWT attachment + automatic 401 refresh interceptor) and typed API module wrappers (`authService.js`, `problemService.js`, `submissionService.js`).
- `hooks/`: Custom React hooks (e.g., `useSubmissionPolling`, `useAuth`, `useDebounce`).
- `contexts/`: React Context providers (e.g., `AuthContext` holding the in-memory access token and current user, `ThemeContext`).
- `utils/`: Pure helpers (date/UTC formatting, difficulty badge styles, error message extraction).

---

## 6. Submission Lifecycle (Run vs Submit)

### A. "Run" Flow (Sample Tests or Custom Input)
1. User clicks **Run** in Monaco Editor -> Frontend calls `POST /api/v1/submissions/run`.
2. Backend validates language and problem, loads only `is_sample = true` test cases (or uses the user's custom `stdin`), and calls Judge0 via the executor interface.
3. Backend returns the run output/verdict directly. **No `submissions` row is created, no points are awarded, and contest rating is unaffected.**

### B. "Submit" Flow (Official Judging)
```mermaid
sequenceDiagram
    participant FE as Frontend (React)
    participant API as Backend (FastAPI)
    participant DB as PostgreSQL (Neon)
    participant BG as Background Task
    participant J0 as Judge0 Server

    FE->>API: POST /api/v1/submissions
    API->>DB: Insert submission (status="pending", check contest timing if contest_id)
    API-->>FE: 202 Accepted (submission id, status="pending")
    API->>BG: Enqueue judge_submission(submission_id)

    loop Poll every ~1.5s until terminal status
        FE->>API: GET /api/v1/submissions/{id}
        API->>DB: Fetch submission + sample/verdict results
        API-->>FE: status="pending" or "running"
    end

    BG->>DB: Update status="running"
    BG->>DB: Load ALL test_cases (sample + hidden)
    BG->>J0: Submit code + test cases via Judge0Client
    alt Judge0 succeeds
        J0-->>BG: Per-test verdicts, time_ms, memory_kb
        BG->>DB: Save submission_test_results (no hidden output), update status="completed", verdict, passed_count
        BG->>DB: If verdict="accepted": award first-solve point_events, update daily_activity & user_stats (and contest_attempts if contest)
    else Judge0 network/provider error
        J0-->>BG: Timeout / HTTP 5xx / Connection Error
        BG->>DB: Update status="system_error", verdict=null (NEVER wrong_answer)
    end

    FE->>API: GET /api/v1/submissions/{id}
    API-->>FE: status="completed" (or "system_error") + verdict
```

### Stuck-Submission Cleanup Job
- Because free-tier web workers can restart or sleep mid-background-task, a cleanup job checks for submissions stuck in `pending` or `running` older than a configured timeout (e.g., 2–5 minutes) and marks them `status = "system_error"`, `verdict = null`.

---

## 7. Known Hosting & Free-Tier Constraints

| Platform | Role | Known Constraints | Verification Status |
| :--- | :--- | :--- | :--- |
| **Render (Free Web Service)** | Backend (FastAPI) | Spins down after **15 minutes of inactivity**, causing a cold-start delay (often 30–60s) on the first request after idle. Has an **ephemeral filesystem** (local files do not persist across deploys/restarts). | Verified behavior; exact monthly free instance hours and bandwidth limits: **TO VERIFY**. |
| **Render (Free Postgres)** | *Not used* | Render's free PostgreSQL tier expires after a trial period, which is why we use Neon instead. | Exact current Render Postgres expiration window (historically 90 days / 30 days): **TO VERIFY**. |
| **Neon (Free Plan — Singapore)** | PostgreSQL Database | Provides managed serverless PostgreSQL across separate dev/test projects on the free plan. Uses **pooled** connections (hostname contains `-pooler`, PgBouncer transaction mode) for `DATABASE_URL` (app runtime) and **direct (non-pooled)** connections for `DIRECT_DATABASE_URL` (Alembic migrations & seeding) and `TEST_DATABASE_URL` (DB tests). | **Verified via Neon docs**: Free plan provides **1 GB storage per project**, up to **100 projects** per account, **100 CU-hours** compute and **5 GB** public egress per project/month, and **scale-to-zero after 5 minutes idle** (fixed on free plan; triggers a brief cold start of a few hundred milliseconds on next connection). `core/database.py` sets `connect_timeout=10`, `pool_pre_ping=True`, and `pool_recycle=300` to tolerate cold-start wake-ups and discard stale idle connections. Neon's PgBouncer (`1.22.0+`) supports protocol-level prepared statements (up to 1,000 per connection) while SQL-level `PREPARE`/`EXECUTE` are unsupported in transaction mode; `core/database.py` sets `prepare_threshold=None` defensively so `psycopg` v3 never risks prepared-statement cache mismatches across pooled connections. **TO VERIFY**: observed Singapore-region cold-start p95 latency from Render free tier under real traffic. |
| **Vercel (Hobby / Free Tier)** | Frontend (React SPA) | Serves static Vite builds globally with automatic preview deployments from GitHub PRs. | Exact monthly bandwidth, build minutes, and commercial-use restrictions: **TO VERIFY**. |
| **Judge0** | Code Execution | Must run separately from Render's FastAPI process. | Free-tier public RapidAPI daily/minute request quotas or self-hosted VPS RAM/CPU requirements: **TO VERIFY** (tracked in `OPEN-004`). |
