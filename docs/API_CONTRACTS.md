# API Contracts (v1)

This document defines the REST API conventions and **Milestone 1** endpoint contracts for **RankUp**. Frontend and backend teams must approve changes to these contracts before beginning parallel implementation.

---

## 1. Global Conventions

- **Base Path**: `/api/v1`
- **Content Type**: `application/json` (UTF-8)
- **Timestamps**: ISO-8601 UTC strings (e.g., `"2026-12-09T10:30:00Z"`).
- **IDs**: UUID v4 strings unless a human-readable `slug` is specified in the path.

### Authentication Header & Cookies
- **Access Token**: `Authorization: Bearer <access_jwt>` (15-minute expiry, HS256, kept in frontend memory only; claims `sub`, `iat`, `exp`, `jti`, `typ="access"`).
- **Refresh Token**: Sent automatically by the browser as an `HttpOnly`, `Secure` (`COOKIE_SECURE`), `SameSite` (`COOKIE_SAMESITE`) cookie named `rankup_refresh` scoped to `/api/v1/auth` (14-day expiry). Never returned in a JSON response body.
- **CSRF Defense on Cookie Endpoints**: `POST /api/v1/auth/refresh` and `POST /api/v1/auth/logout` require header `X-Requested-With: rankup` (`403 FORBIDDEN` if missing/invalid), and if `Origin` is present it must equal `FRONTEND_ORIGIN` (`403 FORBIDDEN` otherwise). Frontend must serialize concurrent `/auth/refresh` calls (no grace window on refresh reuse).

### Standard Error Shape
All `4xx` and `5xx` responses return:
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Problem not found.",
    "details": null
  }
}
```
- `code`: Stable machine-readable uppercase snake-case string.
- `message`: Safe, user-friendly explanation (no stack traces, SQL, or secrets).
- `details`: Optional structured object or array (e.g., field-level `422` validation errors) or `null`.

### Standard Pagination
- **Query Params**: `page` (integer, default `1`, min `1`), `page_size` (integer, default `20`, min `1`, max `100`).
- **Response Shape**:
```json
{
  "items": [],
  "total": 42,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

### Standard HTTP Status Codes
| Code | Meaning | Typical Cause |
| :--- | :--- | :--- |
| `400` | Bad Request | Malformed request semantics or invalid state transition |
| `401` | Unauthorized | Missing, expired, or invalid JWT / refresh cookie |
| `403` | Forbidden | Authenticated user lacks required role (`admin`) or resource ownership |
| `404` | Not Found | Target resource does not exist (or unpublished problem for non-admin) |
| `409` | Conflict | Unique constraint conflict (duplicate email/username/bookmark) |
| `422` | Unprocessable Entity | Pydantic schema / field validation failure |
| `429` | Too Many Requests | Rate limit exceeded |
| `500` | Internal Server Error | Unexpected unhandled server failure |
| `503` | Service Unavailable | Dependent service (e.g. PostgreSQL) unavailable |

---

## 2. Milestone-1 Endpoints

### Health

#### `GET /api/v1/health`
- **Auth**: None | **Role**: Public
- **Request**: None
- **Response (`200 OK`)** *(does not expose `environment` or internal host details)*:
```json
{
  "status": "ok",
  "service": "rankup-api",
  "timestamp": "2026-12-09T10:30:00Z"
}
```
- **Status Codes**: `200`
- **Validation Rules**: None.

#### `GET /api/v1/health/db`
- **Auth**: None | **Role**: Public
- **Request**: None
- **Response (`200 OK`)**:
```json
{
  "status": "ok",
  "database": "connected",
  "timestamp": "2026-12-09T10:30:00Z"
}
```
- **Status Codes**: `200`, `503` (`DATABASE_UNAVAILABLE`, safe message with zero connection details)
- **Validation Rules**: Executes `SELECT 1`.

---

### Auth

#### `POST /api/v1/auth/register`
- **Auth**: None | **Role**: Public (subject to `REGISTRATION_ENABLED`)
- **Request** *(extra fields forbidden -> `422`)*:
```json
{
  "username": "atharva_dev",
  "email": "atharva@example.com",
  "password": "correct-horse-battery-staple"
}
```
- **Response (`201 Created`)** *(logs in directly and sets `HttpOnly` `rankup_refresh` cookie)*:
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "uuid",
    "username": "atharva_dev",
    "email": "atharva@example.com",
    "role": "user",
    "is_email_verified": false,
    "created_at": "2026-12-09T10:30:00Z"
  }
}
```
- **Status Codes**: `201`, `403` (`REGISTRATION_DISABLED`), `409` (`CONFLICT_USERNAME` or `CONFLICT_EMAIL`, case-insensitive), `422` (`VALIDATION_ERROR`), `429` (`RATE_LIMITED` + `Retry-After`), `500`
- **Validation Rules**:
  - `username`: 3–32 chars, regex `^[A-Za-z0-9_]{3,32}$`, reserved usernames (`admin`, `root`, `support`, `rankup`, `system`, `api`, `null`, `deleted_*`, etc.) rejected.
  - `email`: stripped, valid email format, max 255 chars; compared case-insensitively while preserving display casing.
  - `password`: 10–128 chars, no composition rules; rejects passwords containing `username` or `email` local part (case-insensitive) and the 200-word common-password denylist.

#### `POST /api/v1/auth/login`
- **Auth**: None | **Role**: Public
- **Request** *(extra fields forbidden -> `422`)*:
```json
{
  "identifier": "atharva@example.com",
  "password": "correct-horse-battery-staple"
}
```
*(Note: `identifier` accepts either `email` or `username`, matched case-insensitively.)*
- **Response (`200 OK`)** *(updates `last_login_at` and sets `HttpOnly` `rankup_refresh` cookie)*:
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "uuid",
    "username": "atharva_dev",
    "email": "atharva@example.com",
    "role": "user",
    "is_email_verified": false,
    "created_at": "2026-12-09T10:30:00Z"
  }
}
```
- **Status Codes**: `200`, `401` (`INVALID_CREDENTIALS` — unified generic response for unknown user, wrong password, inactive, and deleted accounts), `422`, `429` (`RATE_LIMITED` + `Retry-After`), `500`
- **Validation Rules**: `identifier` non-empty string; `password` non-empty string (max 128 chars).

#### `POST /api/v1/auth/refresh`
- **Auth**: `rankup_refresh` `HttpOnly` cookie + `X-Requested-With: rankup` header | **Role**: Public (cookie-authenticated)
- **Request**: Empty body
- **Response (`200 OK`)** *(rotates token via `SELECT ... FOR UPDATE` and sets new `HttpOnly` `rankup_refresh` cookie)*:
```json
{
  "access_token": "<new_jwt>",
  "token_type": "bearer",
  "expires_in": 900
}
```
- **Status Codes**: `200`, `401` (`UNAUTHENTICATED` — missing, expired, unknown, or revoked/reused token; reuse revokes entire `family_id` and records `token.reuse_detected` in `audit_logs`), `403` (`FORBIDDEN` — missing/invalid `X-Requested-With` or mismatched `Origin`), `429` (`RATE_LIMITED` + `Retry-After`), `500`
- **Validation Rules**: Cookie `rankup_refresh` must be present and valid.

#### `POST /api/v1/auth/logout`
- **Auth**: Optional `rankup_refresh` cookie + `X-Requested-With: rankup` header | **Role**: Public (idempotent)
- **Request**: Empty body
- **Response (`204 No Content`)** *(revokes the presented token's entire `family_id` if found and clears `rankup_refresh` cookie)*
- **Status Codes**: `204`, `403` (`FORBIDDEN` — missing/invalid `X-Requested-With` or mismatched `Origin`), `500`
- **Validation Rules**: Idempotent (`204` even without cookie).

#### `POST /api/v1/auth/change-password`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request** *(extra fields forbidden -> `422`)*:
```json
{
  "current_password": "old-strong-password",
  "new_password": "new-strong-password-2026"
}
```
- **Response (`204 No Content`)** *(revokes all active `refresh_tokens` for the user, logs `password.changed` in `audit_logs`, and clears `rankup_refresh` cookie)*
- **Status Codes**: `204`, `401` (`UNAUTHENTICATED` or `INVALID_CREDENTIALS` for wrong `current_password`), `422` (`VALIDATION_ERROR`), `429` (`RATE_LIMITED` + `Retry-After`), `500`
- **Validation Rules**: `new_password` 10–128 chars, passes password policy (denylist + username/email local-part check), must differ from `current_password`.

---

### Users

#### `GET /api/v1/users/me`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request**: None
- **Response (`200 OK`)**:
```json
{
  "id": "uuid",
  "username": "atharva_dev",
  "email": "atharva@example.com",
  "role": "user",
  "avatar_url": null,
  "is_email_verified": false,
  "timezone": "UTC",
  "created_at": "2026-12-09T10:30:00Z",
  "settings": {
    "theme": "system",
    "notification_preferences": {}
  }
}
```
- **Status Codes**: `200`, `401`, `500`
- **Validation Rules**: None.

#### `PATCH /api/v1/users/me`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request** *(partial update; extra fields forbidden -> `422`; username/email changes unsupported in v1)*:
```json
{
  "avatar_url": "https://example.com/avatar.png",
  "timezone": "Asia/Kolkata",
  "theme": "dark",
  "notification_preferences": {
    "contest_reminders": true
  }
}
```
- **Response (`200 OK`)**: Updated `GET /api/v1/users/me` payload.
- **Status Codes**: `200`, `401`, `422`, `500`
- **Validation Rules**: `avatar_url` valid `https://` URL (max 500 chars) or `null`; `timezone` valid IANA timezone name; `theme` in `["light", "dark", "system"]`; `notification_preferences` JSON object with max 20 keys and strict boolean values only.

#### `DELETE /api/v1/users/me`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request** *(extra fields forbidden -> `422`)*:
```json
{
  "password": "current-strong-password"
}
```
- **Response (`204 No Content`)** *(anonymizes user per S3 `deleted_<8 hex>`, revokes all refresh tokens, writes `account.deleted` audit log, preserves submissions/results, clears `rankup_refresh` cookie)*
- **Status Codes**: `204`, `401` (`UNAUTHENTICATED` or `INVALID_CREDENTIALS`), `422`, `429` (`RATE_LIMITED` + `Retry-After`), `500`

#### `GET /api/v1/users/{user_id}`
- **Auth**: None (Public) | **Role**: Public
- **Request**: Path `user_id` (UUID)
- **Response (`200 OK`)** *(public profile only; excludes `email`, `role`, `settings`, and timestamps beyond `created_at`)*:
```json
{
  "id": "uuid",
  "username": "atharva_dev",
  "avatar_url": null,
  "created_at": "2026-12-09T10:30:00Z",
  "rating": 1200,
  "problems_solved": 12,
  "practice_points": 180,
  "current_streak": 3
}
```
- **Status Codes**: `200`, `404` (missing, inactive, or deleted user), `422`, `500`

---

### Admin (RBAC Check)

#### `GET /api/v1/admin/ping`
- **Auth**: Required (Bearer JWT) | **Role**: `admin` (verified from DB `users.role`)
- **Response (`200 OK`)**:
```json
{
  "status": "ok",
  "role": "admin"
}
```
- **Status Codes**: `200`, `401` (`UNAUTHENTICATED`), `403` (`FORBIDDEN`), `500`

---

### Problems (plus Topics & Languages)

#### `GET /api/v1/problems`
- **Auth**: Optional (Bearer JWT adds `is_solved` & `is_bookmarked` for the caller) | **Role**: Public
- **Query Params**: `page`, `page_size`, `difficulty` (`easy|medium|hard`), `topic` (topic `slug`), `search` (title substring), `bookmarked` (`true|false`, requires auth)
- **Response (`200 OK`)**:
```json
{
  "items": [
    {
      "id": "uuid",
      "slug": "two-sum",
      "title": "Two Sum",
      "difficulty": "easy",
      "topics": [
        { "id": "uuid", "name": "Arrays", "slug": "arrays" }
      ],
      "is_solved": true,
      "is_bookmarked": false
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```
- **Status Codes**: `200`, `401` (if `bookmarked=true` without valid auth), `422`, `500`
- **Validation Rules**: Returns only `is_published = true` problems. `search` max 100 chars.

#### `GET /api/v1/problems/{slug}`
- **Auth**: Optional | **Role**: Public
- **Response (`200 OK`)** — Uses **`ProblemPublicResponse`** (hidden test cases with `is_sample = false` are strictly omitted):
```json
{
  "id": "uuid",
  "slug": "two-sum",
  "title": "Two Sum",
  "statement_md": "Given an array of integers...",
  "difficulty": "easy",
  "input_format": "First line contains...",
  "output_format": "Print two indices...",
  "constraints": "2 <= n <= 10^5",
  "explanation": "Use a hash map...",
  "time_limit_ms": 2000,
  "memory_limit_kb": 262144,
  "topics": [
    { "id": "uuid", "name": "Arrays", "slug": "arrays" }
  ],
  "sample_test_cases": [
    {
      "id": "uuid",
      "position": 1,
      "input": "4\n2 7 11 15\n9",
      "expected_output": "0 1"
    }
  ],
  "templates": [
    {
      "language_id": "uuid",
      "language_slug": "python",
      "language_name": "Python 3.11",
      "starter_code": "def solve():\n    pass\n"
    }
  ],
  "is_bookmarked": false
}
```
- **Status Codes**: `200`, `404` (missing or `is_published = false`), `500`
- **Validation Rules**: `slug` max 128 chars.

#### Public vs Admin Problem Schemas (Explicit Separation)
Hidden test cases (`test_cases` where `is_sample = false`) **never leave the backend** in any public schema. The backend enforces two completely separate Pydantic schemas:

| Field | `ProblemPublicResponse` (Public Routes) | `ProblemAdminResponse` (Admin Routes — Phase TBD) |
| :--- | :--- | :--- |
| Core fields (`id`, `slug`, `title`, `statement_md`, `difficulty`, limits, etc.) | Included (only if `is_published = true`) | Included (published and unpublished) |
| `is_published`, `created_by`, `created_at`, `updated_at` | Omitted (`is_published` always true) | Included |
| `sample_test_cases` (`is_sample = true` only) | Included | Included inside `test_cases` |
| **Hidden test cases (`is_sample = false`)** | **ABSENT — never queried or serialized** | Included (`id`, `input`, `expected_output`, `is_sample`, `position`) |

#### `GET /api/v1/topics`
- **Auth**: None | **Role**: Public
- **Response (`200 OK`)**: `{"items": [{"id": "uuid", "name": "Arrays", "slug": "arrays"}]}`
- **Status Codes**: `200`, `500`

#### `GET /api/v1/languages`
- **Auth**: None | **Role**: Public
- **Response (`200 OK`)**: `{"items": [{"id": "uuid", "name": "Python 3.11", "slug": "python"}]}` (only `is_enabled = true`; `judge0_language_id` is internal).
- **Status Codes**: `200`, `500`

---

### Submissions

#### `POST /api/v1/submissions/run`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Purpose**: Ephemeral execution against either problem sample test cases (`is_sample = true`) or a user-supplied `custom_input`. **Never creates a `submissions` row, awards points, or affects contest rating.**
- **Request**:
```json
{
  "problem_id": "uuid",
  "language_id": "uuid",
  "source_code": "print('0 1')",
  "custom_input": null
}
```
- **Response (`200 OK`)**:
```json
{
  "status": "completed",
  "mode": "samples",
  "results": [
    {
      "position": 1,
      "input": "4\n2 7 11 15\n9",
      "expected_output": "0 1",
      "actual_output": "0 1",
      "verdict": "accepted",
      "time_ms": 24,
      "memory_kb": 9216,
      "stderr": null,
      "compile_output": null
    }
  ]
}
```
- **Status Codes**: `200`, `401`, `404` (unpublished/unknown problem or disabled language), `422`, `429`, `500` (Judge0 failure returns `status: "system_error"` or `503`/`500` safe error without exposing secrets)
- **Validation Rules**: `source_code` non-empty, max 64 KB; `custom_input` optional, max 64 KB; `language_id` must be enabled.

#### `POST /api/v1/submissions`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Purpose**: Creates an official submission in `submissions` with `status: "pending"` and queues background Judge0 evaluation against all sample + hidden test cases.
- **Request**:
```json
{
  "problem_id": "uuid",
  "language_id": "uuid",
  "source_code": "print('0 1')",
  "contest_id": null
}
```
*(In M1, `contest_id` is always `null`; M2 enforces contest timing inside the same DB transaction.)*
- **Response (`202 Accepted`)**:
```json
{
  "id": "uuid",
  "problem_id": "uuid",
  "language_id": "uuid",
  "status": "pending",
  "verdict": null,
  "created_at": "2026-12-09T11:05:00Z"
}
```
- **Status Codes**: `202`, `401`, `403` (if M2 contest window closed), `404`, `422`, `429`, `500`
- **Validation Rules**: `source_code` non-empty, max 64 KB; `problem_id` must exist and be `is_published = true`; `language_id` must exist and be `is_enabled = true`.

#### `GET /api/v1/submissions`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Query Params**: `page`, `page_size`, `problem_id` (optional UUID), `status` (optional), `verdict` (optional)
- **Response (`200 OK`)** *(returns ONLY the authenticated user's own submissions)*:
```json
{
  "items": [
    {
      "id": "uuid",
      "problem_id": "uuid",
      "problem_slug": "two-sum",
      "problem_title": "Two Sum",
      "language_id": "uuid",
      "language_name": "Python 3.11",
      "status": "completed",
      "verdict": "accepted",
      "time_ms": 32,
      "memory_kb": 9400,
      "passed_count": 15,
      "total_count": 15,
      "created_at": "2026-12-09T11:05:00Z",
      "judged_at": "2026-12-09T11:05:03Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```
- **Status Codes**: `200`, `401`, `422`, `500`
- **Validation Rules**: `status` in `["pending", "running", "completed", "system_error"]`; `verdict` in `["accepted", "wrong_answer", "time_limit_exceeded", "memory_limit_exceeded", "runtime_error", "compilation_error"]`.

#### `GET /api/v1/submissions/{id}`
- **Auth**: Required (Bearer JWT) | **Role**: Owner (`submission.user_id == current_user.id`) or `admin`
- **Purpose**: Polled by frontend after `POST /api/v1/submissions` until `status` is `"completed"` or `"system_error"`.
- **Response (`200 OK`)**:
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "problem_id": "uuid",
  "language_id": "uuid",
  "source_code": "print('0 1')",
  "status": "completed",
  "verdict": "accepted",
  "time_ms": 32,
  "memory_kb": 9400,
  "passed_count": 15,
  "total_count": 15,
  "contest_id": null,
  "created_at": "2026-12-09T11:05:00Z",
  "judged_at": "2026-12-09T11:05:03Z",
  "test_results": [
    {
      "position": 1,
      "is_sample": true,
      "verdict": "accepted",
      "time_ms": 18,
      "memory_kb": 9100
    },
    {
      "position": 2,
      "is_sample": false,
      "verdict": "accepted",
      "time_ms": 32,
      "memory_kb": 9400
    }
  ]
}
```
*(Note: `test_results` NEVER includes `input`, `expected_output`, or `actual_output` for hidden test cases where `is_sample = false`.)*
- **Status Codes**: `200`, `401`, `403` (if requested by another user), `404`, `422`, `500`
- **Validation Rules**: `id` must be a valid UUID.

---

### Bookmarks

#### `GET /api/v1/bookmarks`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Query Params**: `page`, `page_size`
- **Response (`200 OK`)**: Paginated list of bookmarked problems (`id`, `slug`, `title`, `difficulty`, `bookmarked_at`).
- **Status Codes**: `200`, `401`, `422`, `500`

#### `POST /api/v1/bookmarks/{problem_id}`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request**: Empty body (path `problem_id` UUID)
- **Response (`201 Created`)**:
```json
{
  "problem_id": "uuid",
  "created_at": "2026-12-09T11:10:00Z"
}
```
- **Status Codes**: `201`, `401`, `404` (problem not found or unpublished), `409` (already bookmarked), `422`, `500`

#### `DELETE /api/v1/bookmarks/{problem_id}`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Response (`204 No Content`)**
- **Status Codes**: `204`, `401`, `404` (bookmark not found), `422`, `500`

---

### Leaderboard

#### `GET /api/v1/leaderboard`
- **Auth**: None | **Role**: Public
- **Query Params**: `page`, `page_size`
- **Response (`200 OK`)** *(ordered by `practice_points DESC`, tie-broken by `problems_solved DESC`, `username ASC`)*:
```json
{
  "items": [
    {
      "rank": 1,
      "username": "atharva_dev",
      "avatar_url": null,
      "practice_points": 450,
      "problems_solved": 20,
      "current_streak": 6,
      "current_rating": 1200
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5
}
```
- **Status Codes**: `200`, `422`, `500`
- **Validation Rules**: Only active users (`is_active = true`) are listed; `email` and private fields are never exposed.

---

## 3. Later-Phase Modules (Out of Scope for M1)

The following API groups are intentionally excluded from Milestone 1 and are **TO BE DEFINED IN THEIR PHASE**:

- **Contests (`/api/v1/contests/...`)**: **TO BE DEFINED IN THEIR PHASE** (Milestone 2 — Phase 7)
- **Ratings (`/api/v1/ratings/...`)**: **TO BE DEFINED IN THEIR PHASE** (Milestone 2 — Phase 8)
- **Aptitude & Placement (`/api/v1/aptitude/...`, `/api/v1/tracks/...`)**: **TO BE DEFINED IN THEIR PHASE** (Milestone 3 — Phase 9)
- **Analytics & Achievements (`/api/v1/analytics/...`, `/api/v1/achievements/...`)**: **TO BE DEFINED IN THEIR PHASE** (Milestone 3 — Phase 10)
- **Admin (`/api/v1/admin/...`)**: **TO BE DEFINED IN THEIR PHASE** (Problem/Contest/Aptitude management & `audit_logs` endpoints; note that `ProblemAdminResponse` will be used here)
- **Auth Phase 2b (`/api/v1/auth/verify-email`, `/api/v1/auth/forgot-password`, `/api/v1/auth/reset-password`)**: **TO BE DEFINED IN THEIR PHASE** (Phase 2b)
