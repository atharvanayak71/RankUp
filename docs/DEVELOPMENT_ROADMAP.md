# Development Roadmap (Phases 0–12)

RankUp is organized into **4 Milestones** spanning **13 Phases (0–12)** so the team ships a working practice platform early and layers contests, aptitude, and hardening incrementally.

---

## Milestone 1: Usable Practice Platform (Phases 0–6)

| Phase | Name | Scope & Key Deliverables | Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 0** | **Documentation & Repo Scaffold** | Folder structure, `.gitignore`, `.env.example`, `DECISION_LOG.md`, `DATABASE_SCHEMA.md`, `API_CONTRACTS.md`, `ARCHITECTURE.md`, `SECURITY.md`, `TEAM_RESPONSIBILITIES.md`, `DEVELOPMENT_ROADMAP.md`, `README.md`, `CHANGELOG.md`. | All Phase 0 docs approved by all 4 team members; zero application code written yet. |
| **Phase 1** | **Project Init & Database Baseline** | Initialize FastAPI (`backend/`) and React+Vite+Tailwind (`frontend/`), configure SQLAlchemy + Alembic, create initial migration for M1 tables, implement `GET /api/v1/health`. | Backend connects to Supabase Postgres; frontend builds cleanly; `/api/v1/health` returns `200 OK`. |
| **Phase 2** | **Identity & Authentication** | Implement `users`, `user_settings`, `refresh_tokens`, Argon2id hashing, 15-min in-memory JWT, 14-day rotated `HttpOnly` refresh cookie + family reuse detection, RBAC dependencies, `/users/me`, `/users/{username}`, rate limits on login/register. *(Phase 2b: Email verification & password reset with `EMAIL_API_KEY`—resolves `OPEN-005`.)* | Register, login, silent refresh, logout, and password change work end-to-end with security tests passing. |
| **Phase 3** | **Problem Catalog & Bookmarks** | Implement `topics`, `problems`, `problem_topics`, `test_cases`, `languages`, `problem_templates`, `bookmarks`; strict `ProblemPublicResponse` vs `ProblemAdminResponse` separation; seed starter problems and languages; problem list & solver UI with Monaco Editor. | Users can browse/filter problems, view sample tests & starter code, and bookmark problems; zero hidden tests leaked. |
| **Phase 4** | **Judge0 Integration & Submissions** | Build `CodeExecutorInterface` + `Judge0Client`; implement `POST /submissions/run` (ephemeral), `POST /submissions` (`pending` + background task), `GET /submissions`, `GET /submissions/{id}` polling, `system_error` handling, and stuck-submission cleanup job. | Users can Run sample/custom inputs and Submit code to receive real Judge0 verdicts asynchronously. |
| **Phase 5** | **Practice Points & Leaderboard** | Implement `point_events` (`UNIQUE(user_id, problem_id)`), `user_stats` cache updates, `daily_activity` tracking, and `GET /api/v1/leaderboard`. | First accepted solve awards Easy 10 / Medium 25 / Hard 50 points once; leaderboard and profile stats render accurately. |
| **Phase 6** | **Milestone 1 Polish & Verification** | End-to-end testing of M1 flows, responsive UI polish, error state handling, rate-limit verification, and M1 staging deploy check. | **M1 Complete**: Public users can register, solve coding problems, earn practice points, and appear on the leaderboard. |

---

## Milestone 2: Contests & Rating (Phases 7–8)

| Phase | Name | Scope & Key Deliverables | Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 7** | **Contests & Server-Enforced Timing** | Resolve `OPEN-001` (scoring style) & `OPEN-003` (anytime attempts). Define M2 contest API contracts. Implement `contests`, `contest_problems`, `contest_registrations`, `contest_attempts`, transactional contest timing validation on `POST /submissions`, and live contest scoreboard. | Users can register, start scheduled or anytime contests, and submit within server-enforced deadlines. |
| **Phase 8** | **Contest Finalization & Rating System** | Resolve `OPEN-002` (rating formula & K-factor). Implement contest finalization (`contest_results`, `contests.finalized_at`), `rating_history`, `user_stats.current_rating` updates for `is_rated = true` contests, and Recharts rating history graphs. | Contests finalize deterministically; rated contests update ratings and plot rating progression on profiles. |

---

## Milestone 3: Aptitude & Analytics (Phases 9–10)

| Phase | Name | Scope & Key Deliverables | Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 9** | **Aptitude Bank & Placement Tracks** | Define M3 aptitude API contracts. Implement `aptitude_categories`, `aptitude_questions`, `aptitude_options` (hiding `is_correct` before submit), `placement_tracks`, `track_sections`, `track_section_questions`, `aptitude_attempts` (timed/untimed), and `aptitude_responses`. Seed TCS NQT, Infosys SP/DSE, and General tracks. | Users can practice category quizzes or timed placement mock tests and review explanations post-submission. |
| **Phase 10** | **Analytics & Achievements** | Define analytics API contracts. Implement topic mastery breakdowns, submission/accuracy charts (Recharts), `daily_activity` contribution heatmaps, streaks, `achievements` / `user_achievements` rule evaluation, and `user_stats` reconciliation job. | Profile and analytics dashboards display streaks, heatmaps, mastery charts, and earned badges. |

---

## Milestone 4: QA & Production Deployment (Phases 11–12)

| Phase | Name | Scope & Key Deliverables | Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 11** | **Security, QA & Performance Audit** | Full audit against `docs/SECURITY.md`; automated tests for RBAC, hidden test isolation, token reuse revocation, contest timing boundaries, and Judge0 failure handling; frontend accessibility and bundle checks. | Zero critical/high security findings; regression test suite green. |
| **Phase 12** | **Production Launch** | Finalize `OPEN-004` (production Judge0 hosting) and `OPEN-006` (custom domain). Deploy frontend to Vercel, backend to Render, DB on Supabase; verify CORS, `Secure` cookies, health checks, and monitoring; tag `v1.0.0`. | Public production launch live, stable, and documented in `CHANGELOG.md`. |
