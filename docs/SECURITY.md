# Security Specification & Checklist

This document defines the security controls and engineering rules for **RankUp**. Every pull request touching auth, data access, submissions, or infrastructure must satisfy these checks.

---

## 1. Password Hashing
- [x] Hash all user passwords with **Argon2** (`argon2id`, `time_cost=3`, `memory_cost=65536` [64 MiB], `parallelism=1`) using `argon2-cffi`, with `check_needs_rehash` upgrades on login.
- [x] Never store plaintext passwords, reversible encrypted passwords, or fast hashes (MD5, SHA-1, SHA-256) for passwords.
- [x] Never log passwords or password hashes in request logs, exception traces, OpenAPI schemas, or audit logs.
- [x] Enforce password length `10` to `128` characters, reject passwords containing the username or email local part (case-insensitive), and reject a built-in denylist of 200 common passwords (`app/services/auth/common_passwords_200.txt`).

## 2. Token Handling & Session Security
- [x] **Access Token (JWT)**:
  - Signed with strong `JWT_SECRET` (minimum 32 characters enforced at startup; algorithm fixed to `HS256` in code, `alg=none` rejected).
  - Short expiration: `ACCESS_TOKEN_MINUTES=15`.
  - Include standard claims (`sub`, `iat`, `exp`, `jti`, `typ="access"`). Role is **never** trusted from JWT claims; authorization loads the active, non-deleted `User` from PostgreSQL on every request.
  - **Frontend storage**: Held in JavaScript memory (React state/context) **only**. Never store access tokens in `localStorage`, `sessionStorage`, or non-`HttpOnly` cookies.
  - *Accepted limitation*: Already-issued access tokens remain valid until they expire (max 15 minutes) after password change or account deletion because `users` has no `token_version` column.
- [x] **Refresh Token**:
  - Generated using a cryptographically secure PRNG (`secrets.token_urlsafe(48)`).
  - Long expiration: `REFRESH_TOKEN_DAYS=14`.
  - Sent exclusively via `Set-Cookie` (`rankup_refresh`) with `HttpOnly`, `Secure` (`COOKIE_SECURE`), `SameSite` (`COOKIE_SAMESITE`), and `Path=/api/v1/auth`. Never returned in a JSON response body.
  - **Database storage**: Store **only** the SHA-256 hex digest in `refresh_tokens.token_hash`. Never store the raw refresh token in PostgreSQL.
  - **Rotation**: Every `/api/v1/auth/refresh` call locks the row (`SELECT ... FOR UPDATE`), revokes the presented token (`revoked_at`, `replaced_by_id`), and issues a new token in the same `family_id` in one transaction (strict, no grace window—frontend must serialize refreshes).
  - **Reuse Detection**: If an already-revoked refresh token is presented, immediately revoke **all** tokens sharing that `family_id`, write an `audit_logs` entry (`token.reuse_detected`), and return `401`.
  - **Revocation on Events**: Logout revokes the current token's family; password change and account deletion revoke **all** active refresh tokens for that `user_id`.
  - **CSRF Defense**: Cookie-authenticated endpoints (`/auth/refresh`, `/auth/logout`) require `X-Requested-With: rankup` and reject mismatched `Origin` headers (`403 Forbidden`).

## 3. Role-Based Access Control (RBAC)
- [x] Supported roles: `user`, `admin` (stored in `users.role`).
- [x] Enforce authentication and roles exclusively in FastAPI backend dependencies (`get_current_user`, `require_admin`), reading `users.role` from PostgreSQL on every request.
- [x] New registrations always default to `role = "user"` and forbid extra request fields (`extra="forbid"`).
- [x] Return `401` (`UNAUTHENTICATED`) when missing/invalid credentials, and `403` (`FORBIDDEN`) when authenticated as `user` on an `admin` route.

## 4. Hidden Test Case & Answer Protection
- [ ] Maintain **separate Pydantic response schemas** for public problem views (`ProblemPublicResponse`) and admin problem views (`ProblemAdminResponse`).
- [ ] Public problem endpoints query only `test_cases` where `is_sample = true`. Hidden test cases (`is_sample = false`) never leave the backend.
- [ ] `submission_test_results` **must never store** expected output or actual output for hidden test cases (only `verdict`, `time_ms`, `memory_kb`).
- [ ] `aptitude_options.is_correct` **must never be sent** to clients while an `aptitude_attempts` record is unsubmitted (`submitted_at IS NULL`).

## 5. User Data Isolation
- [ ] Users can read **only their own** `submissions.source_code` (admins may inspect submissions for moderation/debugging if needed, documented via audit logs).
- [ ] Public leaderboards and profiles must expose only public fields (`username`, `avatar_url`, stats, rating) — never `email`, `password_hash`, `refresh_tokens`, or `user_settings`.
- [ ] Ownership checks (`resource.user_id == current_user.id`) must be enforced in the service/repository layer for submissions, bookmarks, settings, and aptitude attempts.

## 6. Rate Limiting Plan
Apply rate limits (returning `429 Too Many Requests` with `Retry-After` and `{"error": {"code": "RATE_LIMITED", ...}}`) on sensitive and compute-heavy endpoints:
- [x] `POST /api/v1/auth/login`: `10 / 15 min` per IP and `5 / 15 min` per normalized identifier (configurable; socket IP unless `TRUST_PROXY_HEADERS=true`).
- [x] `POST /api/v1/auth/register`: `5 / hour` per IP (configurable).
- [ ] `POST /api/v1/submissions/run`: per-user and per-IP limit (e.g., 10 requests/minute) to protect Judge0 quota.
- [ ] `POST /api/v1/submissions`: per-user limit (e.g., 5 submissions/minute) to prevent Judge0 queue flooding.
- [x] `POST /api/v1/auth/refresh`: `60 / hour` per IP (configurable); `POST /api/v1/auth/change-password` and `DELETE /api/v1/users/me`: `5 / hour` per user.

## 7. CORS Policy
- [x] Configure FastAPI `CORSMiddleware` using `FRONTEND_ORIGIN` from environment variables (never `*` when `allow_credentials=True`).
- [x] Explicitly allow only required HTTP methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`) and headers (`Authorization`, `Content-Type`, `X-Requested-With`, `Origin`).
- [x] Enable `allow_credentials=True` so the browser can transmit the `HttpOnly` refresh cookie to `/api/v1/auth/refresh` and `/api/v1/auth/logout`.

## 8. Secrets Handling
- [ ] Keep `.env` out of Git via `.gitignore`; commit only `.env.example` with empty placeholder keys.
- [ ] Never hardcode `JWT_SECRET`, `DATABASE_URL`, `DIRECT_DATABASE_URL`, `TEST_DATABASE_URL`, `JUDGE0_AUTH_TOKEN`, or `EMAIL_API_KEY` in source code, tests, or documentation, and ensure DB test fixtures mask URLs so credentials never appear in pytest tracebacks.
- [ ] Store production secrets exclusively in Render / Vercel environment variable dashboards.
- [ ] Rotate secrets immediately if accidental exposure is suspected.

## 9. SQL Injection Prevention
- [ ] Use SQLAlchemy ORM and parameterized bound queries exclusively.
- [ ] Never construct SQL queries using Python f-strings, `%` formatting, or string concatenation with user input.
- [ ] Validate and constrain sort columns, filter enums, and pagination parameters via Pydantic / explicit allowlists before passing to queries.

## 10. Code-Execution Isolation Rules
- [ ] **Never** execute user-submitted code inside the FastAPI process or on the Render web server (`exec`, `eval`, `subprocess`, `os.system` are strictly forbidden).
- [ ] Route all code execution through the dedicated Judge0 client interface to an isolated Judge0 instance.
- [ ] Always pass problem-configured `time_limit_ms` and `memory_limit_kb` (within safe platform caps) to Judge0.
- [ ] Ensure `JUDGE0_AUTH_TOKEN` is only used server-to-server by the backend and never exposed to the frontend.

## 11. Logging Without Secrets
- [ ] Configure structured logging that automatically redacts/excludes `Authorization` headers, `Cookie` / `Set-Cookie` headers, passwords, refresh tokens, API keys, and full user `source_code` in error dumps.
- [ ] Log security-relevant events (`login_failed`, `token_reuse_detected`, `admin_action`, `role_change`) to application logs and/or `audit_logs` with `actor_user_id`, `action`, and safe metadata.

## 12. Safe Error Messages
- [x] Return uniform JSON errors: `{"error": {"code": "...", "message": "...", "details": ...}}`.
- [x] Never expose Python tracebacks, SQL query text, database constraint names, or internal file paths in HTTP `500` responses.
- [x] Authentication failures (`login`) return a generic `401 INVALID_CREDENTIALS` (`"Invalid credentials."`) with Argon2id dummy hashing on unknown, inactive, and deleted accounts so response body and timing do not leak account existence.

## 13. Contest Timing Rules
- [ ] Enforce all contest windows (`start_time`, `end_time`, `deadline_at`) using the server's UTC clock (`NOW()`), never client-supplied timestamps.
- [ ] Perform the contest eligibility, registration/attempt lookup, and timing boundary check **inside the same database transaction** that inserts the `submissions` row.
- [ ] Reject submissions outside the active contest or attempt window with `403 Forbidden` or `409 Conflict` before queuing Judge0 execution.

## 14. Database Row Level Security (Defense in Depth)
- [ ] Keep PostgreSQL Row Level Security (`ENABLE ROW LEVEL SECURITY`, without `FORCE` and with zero permissive policies) enabled on all 32 application tables as **defense in depth**: any unprivileged database role is denied table access by default, while the FastAPI backend connects with the privileged owner/Neon role (`BYPASSRLS` / table owner) unaffected. Every future migration adding an application table must also enable RLS.
