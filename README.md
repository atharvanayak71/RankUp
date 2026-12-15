# RankUp

- **Status:** Phase 2B — Authentication & User Accounts (backend)

RankUp is a public competitive programming, timed contest, aptitude, and placement-preparation platform designed for college students and job seekers. It brings together algorithmic coding practice, rated and anytime contests, structured company placement tracks (such as TCS NQT and Infosys SP/DSE), and progress analytics in one unified platform.

---

## Tech Stack

- **Frontend:** React + Vite (JavaScript), React Router, Tailwind CSS, Monaco Editor, Recharts, Axios, Lucide React
- **Backend:** Python, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic (modular monolith)
- **Database:** PostgreSQL (Neon) via `psycopg` v3
- **Authentication:** Argon2 (`argon2-cffi`) password hashing, short-lived in-memory JWT (`PyJWT`) access tokens, `HttpOnly` rotated refresh token cookies
- **Code Execution:** Judge0 (isolated external execution server)
- **Hosting Targets (Free Tier):** Vercel (frontend), Render (backend), Neon (PostgreSQL)

---

## Repository Structure

```text
RankUp/
├── backend/
│   ├── app/
│   │   ├── api/v1/         # Versioned routers (health + module placeholders)
│   │   ├── core/           # Config, database, structured logging, error handlers
│   │   ├── models/         # SQLAlchemy ORM models (Phase 2+)
│   │   ├── schemas/        # Pydantic v2 schemas (Phase 2+)
│   │   ├── services/       # Business logic module packages
│   │   ├── repositories/   # Data access layer (Phase 2+)
│   │   ├── integrations/   # External adapters (Judge0, Email) (Phase 2b/4+)
│   │   ├── workers/        # Background tasks & cleanup jobs (Phase 4+)
│   │   ├── utils/          # Shared helpers
│   │   └── main.py         # FastAPI app factory & CORS setup
│   ├── migrations/         # Alembic migration environment
│   ├── tests/              # Pytest suite
│   ├── alembic.ini
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── contexts/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/          # StatusPage at "/"
│   │   ├── services/       # apiClient (Axios) & healthService
│   │   ├── styles/         # Dark-first CSS & Tailwind design tokens
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/
│   ├── architecture/
│   ├── database/
│   ├── api/
│   ├── development/
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── API_CONTRACTS.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── SECURITY.md
│   ├── TEAM_RESPONSIBILITIES.md
│   └── DECISION_LOG.md
├── .env.example
├── .gitignore
├── CHANGELOG.md
└── README.md
```

---

## Local Development Setup

### Prerequisites
- **Python** 3.11+ (tested on 3.13.7)
- **Node.js** 20+ and **npm** (tested on Node 24.14.1 / npm 11.11.0)
- **PostgreSQL** connection strings (Neon free tier) for `/api/v1/health/db`, Alembic, and DB tests

### 1. Run Backend (`backend/`)
1. Create and activate a virtual environment inside `backend/`:
   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install pinned dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Copy the root `.env.example` to `backend/.env` and fill in your local values:
   - `JWT_SECRET` (**required**, minimum 32 characters; algorithm is fixed to `HS256`)
   - `DATABASE_URL` — Neon **pooled** connection string (hostname contains `-pooler`) used by the FastAPI application at runtime (expected format: `postgresql+psycopg://<user>:<password>@<ep-xxx-pooler.region.aws.neon.tech>/<dbname>?sslmode=require`; standard `postgres://` or `postgresql://` URLs are normalized automatically).
   - `DIRECT_DATABASE_URL` — Neon **direct (non-pooled)** connection string (hostname without `-pooler`) used by Alembic migrations and the seed script (falls back to `DATABASE_URL` if unset).
   - `TEST_DATABASE_URL` — Separate isolated Neon **direct (non-pooled)** connection string for pytest DB tests (`test_db_schema_and_constraints.py` and `test_auth_and_users.py` refuse to run if identical to `DATABASE_URL` or `DIRECT_DATABASE_URL`).
   - `FRONTEND_ORIGIN` (e.g. `http://localhost:5173`)
   - `ACCESS_TOKEN_MINUTES=15`, `REFRESH_TOKEN_DAYS=14`
   - `COOKIE_SECURE` & `COOKIE_SAMESITE`:
     - Local HTTP development (`http://localhost`): `COOKIE_SECURE=false`, `COOKIE_SAMESITE=lax`
     - Production cross-site (Vercel frontend + Render backend): `COOKIE_SECURE=true`, `COOKIE_SAMESITE=none`
     - Production shared custom domain: `COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax`
   - `REGISTRATION_ENABLED=true` (set `false` to block new signups with `403 REGISTRATION_DISABLED`)
   - `TRUST_PROXY_HEADERS=false` (set `true` only behind a trusted proxy so rate limiting reads `X-Forwarded-For`)
   - Leave `JUDGE0_URL`, `JUDGE0_AUTH_TOKEN`, `EMAIL_API_KEY` blank until later phases.
   > **Neon Cold Starts & Connection Options:** Neon's free plan scales compute to zero after ~5 minutes idle, so the first connection after idle incurs a brief cold-start wake-up. `backend/app/core/database.py` sets `connect_timeout=10`, `pool_pre_ping=True`, `pool_recycle=300`, and `prepare_threshold=None` (for PgBouncer transaction-pooler compatibility).
4. Start the FastAPI server:
   ```powershell
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   OpenAPI docs are available at `http://localhost:8000/docs`.

### 2. Run Frontend (`frontend/`)
1. Install npm packages:
   ```powershell
   cd frontend
   npm install
   ```
2. Optionally copy `frontend/.env.example` to `frontend/.env` if overriding the default API URL (`http://localhost:8000/api/v1`).
3. Start the Vite dev server:
   ```powershell
   npm run dev
   ```
   Useful scripts: `npm run build`, `npm run preview`, `npm run lint`.

### 3. Run Tests
- **Backend (`pytest`)**:
  ```powershell
  cd backend
  .\venv\Scripts\pytest.exe -v
  ```
- **Frontend (`build` & `lint`)**:
  ```powershell
  cd frontend
  npm run lint
  npm run build
  ```

### 4. Promote an Admin User & Test Auth Locally (PowerShell)
- **Promote an existing user to `admin`** (refuses deleted/inactive users; logs `admin.promoted` in `audit_logs`):
  ```powershell
  cd backend
  .\venv\Scripts\python.exe -m scripts.make_admin <username>
  ```
- **Register, login, call `/users/me`, refresh, and logout**:
  ```powershell
  $base = "http://localhost:8000/api/v1"
  $reg = Invoke-RestMethod -Method Post -Uri "$base/auth/register" -SessionVariable sess -ContentType "application/json" -Body '{"username":"demo_user","email":"demo@example.com","password":"correct-horse-battery-staple"}'
  $login = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -WebSession $sess -ContentType "application/json" -Body '{"identifier":"demo_user","password":"correct-horse-battery-staple"}'
  $me = Invoke-RestMethod -Method Get -Uri "$base/users/me" -Headers @{ Authorization = "Bearer $($login.access_token)" }
  $refreshed = Invoke-RestMethod -Method Post -Uri "$base/auth/refresh" -WebSession $sess -Headers @{ "X-Requested-With" = "rankup" }
  Invoke-RestMethod -Method Post -Uri "$base/auth/logout" -WebSession $sess -Headers @{ "X-Requested-With" = "rankup" }
  ```

### 5. Troubleshooting
- **Windows DNS (`getaddrinfo failed` for Neon host):** If Windows reports `getaddrinfo failed` when resolving your Neon endpoint hostname, change your Windows network adapter DNS servers (both IPv4 and IPv6) to a public DNS provider (e.g., Cloudflare `1.1.1.1` / `2606:4700:4700::1111` or Google `8.8.8.8` / `2001:4860:4860::8888`).

---

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Contracts (v1)](docs/API_CONTRACTS.md)
- [Decision Log](docs/DECISION_LOG.md)
- [Security Specification](docs/SECURITY.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Team Responsibilities & Git Workflow](docs/TEAM_RESPONSIBILITIES.md)
- [Changelog](CHANGELOG.md)
