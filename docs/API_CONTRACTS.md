# API Contracts (v1)

This document defines the REST API conventions and **Milestone 1** endpoint contracts for **RankUp**. Frontend and backend teams must approve changes to these contracts before beginning parallel implementation.

---

## 1. Global Conventions

- **Base Path**: `/api/v1`
- **Content Type**: `application/json` (UTF-8)
- **Timestamps**: ISO-8601 UTC strings (e.g., `"2026-12-09T10:30:00Z"`).
- **IDs**: UUID v4 strings unless a human-readable `slug` is specified in the path.

### Authentication Header & Cookies
- **Access Token**: `Authorization: Bearer <access_jwt>` (15-minute expiry, kept in frontend memory only).
- **Refresh Token**: Sent automatically by the browser as an `HttpOnly`, `Secure` cookie named `refresh_token` scoped to `/api/v1/auth` (14-day expiry).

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
- **Auth**: None | **Role**: Public
- **Request**:
```json
{
  "username": "atharva_dev",
  "email": "atharva@example.com",
  "password": "StrongPassword123!"
}
```
- **Response (`201 Created`)** *(also sets `HttpOnly; Secure` `refresh_token` cookie)*:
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
- **Status Codes**: `201`, `409` (username or email already taken, case-insensitive), `422`, `429`, `500`
- **Validation Rules**:
  - `username`: 3–32 chars, regex `^[a-zA-Z0-9_]+$`.
  - `email`: valid email format, max 255 chars.
  - `password`: min 8 chars, max 128 chars.

#### `POST /api/v1/auth/login`
- **Auth**: None | **Role**: Public
- **Request**:
```json
{
  "identifier": "atharva@example.com",
  "password": "StrongPassword123!"
}
```
*(Note: `identifier` accepts either `email` or `username`, matched case-insensitively.)*
- **Response (`200 OK`)** *(sets `HttpOnly; Secure` `refresh_token` cookie)*:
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
    "is_email_verified": false
  }
}
```
- **Status Codes**: `200`, `401` (generic `"Invalid credentials"`), `403` (`is_active == false`), `422`, `429`, `500`
- **Validation Rules**: `identifier` non-empty string; `password` non-empty string.

#### `POST /api/v1/auth/refresh`
- **Auth**: `refresh_token` `HttpOnly` cookie | **Role**: Public (cookie-authenticated)
- **Request**: Empty body
- **Response (`200 OK`)** *(rotates token and sets new `HttpOnly; Secure` `refresh_token` cookie)*:
```json
{
  "access_token": "<new_jwt>",
  "token_type": "bearer",
  "expires_in": 900
}
```
- **Status Codes**: `200`, `401` (missing, expired, revoked, or reused token — reuse revokes entire `family_id`), `429`, `500`
- **Validation Rules**: Cookie `refresh_token` must be present and valid.

#### `POST /api/v1/auth/logout`
- **Auth**: Optional/Required (`refresh_token` cookie and/or Bearer JWT) | **Role**: `user`, `admin`
- **Request**: Empty body
- **Response (`204 No Content`)** *(revokes current refresh token in DB and clears `refresh_token` cookie)*
- **Status Codes**: `204`, `401`, `500`
- **Validation Rules**: None.

#### `POST /api/v1/auth/change-password`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request**:
```json
{
  "current_password": "OldPassword123!",
  "new_password": "NewStrongPassword456!"
}
```
- **Response (`200 OK`)** *(revokes all active `refresh_tokens` for the user and clears cookie)*:
```json
{
  "message": "Password updated. Please sign in again."
}
```
- **Status Codes**: `200`, `401` (invalid JWT or wrong `current_password`), `422`, `429`, `500`
- **Validation Rules**: `new_password` 8–128 chars, must differ from `current_password`.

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
  "created_at": "2026-12-09T10:30:00Z",
  "last_login_at": "2026-12-09T11:00:00Z",
  "settings": {
    "theme": "dark",
    "notification_preferences": {}
  },
  "stats": {
    "problems_solved": 12,
    "easy_solved": 8,
    "medium_solved": 4,
    "hard_solved": 0,
    "practice_points": 180,
    "current_streak": 3,
    "longest_streak": 5,
    "current_rating": 1200,
    "last_active_date": "2026-12-09"
  }
}
```
- **Status Codes**: `200`, `401`, `500`
- **Validation Rules**: None.

#### `PATCH /api/v1/users/me`
- **Auth**: Required (Bearer JWT) | **Role**: `user`, `admin`
- **Request** *(partial update)*:
```json
{
  "avatar_url": "https://example.com/avatar.png",
  "settings": {
    "theme": "light",
    "notification_preferences": {
      "contest_reminders": true
    }
  }
}
```
- **Response (`200 OK`)**: Updated `GET /api/v1/users/me` payload.
- **Status Codes**: `200`, `401`, `422`, `500`
- **Validation Rules**: `avatar_url` valid `http`/`https` URL (max 500 chars) or `null`; `settings.theme` in `["light", "dark", "system"]`. Role/email/stats cannot be modified here.

#### `GET /api/v1/users/{username}`
- **Auth**: None (Public) | **Role**: Public
- **Request**: Path `username`
- **Response (`200 OK`)** *(excludes `email`, `settings`, and private credentials)*:
```json
{
  "username": "atharva_dev",
  "avatar_url": null,
  "created_at": "2026-12-09T10:30:00Z",
  "stats": {
    "problems_solved": 12,
    "easy_solved": 8,
    "medium_solved": 4,
    "hard_solved": 0,
    "practice_points": 180,
    "current_streak": 3,
    "longest_streak": 5,
    "current_rating": 1200,
    "last_active_date": "2026-12-09"
  }
}
```
- **Status Codes**: `200`, `404`, `500`
- **Validation Rules**: `username` matched case-insensitively (`LOWER(username)`).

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
