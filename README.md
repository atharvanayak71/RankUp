# RankUp

**Status:** Phase 1 - project setup

RankUp is a public competitive programming, timed contest, aptitude, and placement-preparation platform designed for college students and job seekers. It brings together algorithmic coding practice, rated and anytime contests, structured company placement tracks (such as TCS NQT and Infosys SP/DSE), and progress analytics in one unified platform.

---

## Tech Stack

- **Frontend:** React + Vite (JavaScript), React Router, Tailwind CSS, Monaco Editor, Recharts, Axios, Lucide React
- **Backend:** Python, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic (modular monolith)
- **Database:** PostgreSQL (Supabase) via `psycopg` v3
- **Authentication:** Argon2 (`argon2-cffi`) password hashing, short-lived in-memory JWT (`PyJWT`) access tokens, `HttpOnly` rotated refresh token cookies
- **Code Execution:** Judge0 (isolated external execution server)
- **Hosting Targets (Free Tier):** Vercel (frontend), Render (backend), Supabase (PostgreSQL)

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
- **PostgreSQL** connection string (e.g., Supabase) for `/api/v1/health/db` and Alembic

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
   - `JWT_SECRET` (**required**, e.g. a random 32+ char secret)
   - `DATABASE_URL` (expected format: `postgresql+psycopg://<user>:<password>@<host>:<port>/<dbname>?sslmode=require`; standard `postgres://` or `postgresql://` URLs are normalized automatically)
   - `FRONTEND_ORIGIN` (e.g. `http://localhost:5173`)
   - `ACCESS_TOKEN_MINUTES=15`, `REFRESH_TOKEN_DAYS=14`
   - Leave `JUDGE0_URL`, `JUDGE0_AUTH_TOKEN`, `EMAIL_API_KEY` blank until later phases.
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
