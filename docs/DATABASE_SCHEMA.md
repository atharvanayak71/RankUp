# Database Schema Specification

PostgreSQL (hosted on **Supabase**). All primary keys (where single-column) are `uuid` (`gen_random_uuid()`), and all timestamps are `timestamptz` stored in **UTC**.

---

## Entity-Relationship Diagram (All 32 Tables)

```mermaid
erDiagram
    users ||--o| user_settings : "has settings"
    users ||--o{ refresh_tokens : "holds"
    refresh_tokens |o--o| refresh_tokens : "replaced_by"
    users |o--o{ audit_logs : "acts in"

    users |o--o{ problems : "creates"
    problems ||--o{ problem_topics : "tagged via"
    topics ||--o{ problem_topics : "tags"
    problems ||--o{ test_cases : "has"
    problems ||--o{ problem_templates : "has starter"
    languages ||--o{ problem_templates : "used in"
    users ||--o{ bookmarks : "saves"
    problems ||--o{ bookmarks : "bookmarked by"

    users ||--o{ submissions : "submits"
    problems ||--o{ submissions : "attempted by"
    languages ||--o{ submissions : "compiled with"
    contests |o--o{ submissions : "scoped to"
    contest_problems |o--o{ submissions : "validates contest problem"
    submissions ||--o{ submission_test_results : "records"
    test_cases |o--o{ submission_test_results : "evaluated in"

    users ||--o{ point_events : "earns"
    problems ||--o{ point_events : "awards"
    users ||--|| user_stats : "caches"
    users ||--o{ daily_activity : "logs"
    users ||--o{ user_achievements : "unlocks"
    achievements ||--o{ user_achievements : "earned by"

    users |o--o{ contests : "organizes"
    contests ||--o{ contest_problems : "includes"
    problems ||--o{ contest_problems : "featured in"
    contests ||--o{ contest_registrations : "registers"
    users ||--o{ contest_registrations : "joins"
    contests ||--o{ contest_attempts : "tracks"
    users ||--o{ contest_attempts : "attempts"
    contests ||--o{ contest_results : "finalizes"
    users ||--o{ contest_results : "places in"
    contests ||--o{ rating_history : "updates"
    users ||--o{ rating_history : "rated in"

    aptitude_categories |o--o{ aptitude_categories : "parent of"
    aptitude_categories ||--o{ aptitude_questions : "categorizes"
    aptitude_questions ||--o{ aptitude_options : "offers"
    placement_tracks ||--o{ track_sections : "contains"
    track_sections ||--o{ track_section_questions : "maps"
    aptitude_questions ||--o{ track_section_questions : "assigned to"
    users ||--o{ aptitude_attempts : "takes"
    placement_tracks |o--o{ aptitude_attempts : "targets"
    aptitude_categories |o--o{ aptitude_attempts : "focuses"
    aptitude_attempts ||--o{ aptitude_responses : "answers"
    aptitude_questions ||--o{ aptitude_responses : "answered in"
    aptitude_options |o--o{ aptitude_responses : "selected in"

    users {
        uuid id PK
        varchar username UK
        varchar email UK
        text password_hash
        varchar role
        text avatar_url
        varchar timezone
        boolean is_email_verified
        boolean is_active
        timestamptz created_at
        timestamptz last_login_at
        timestamptz deleted_at
    }
    user_settings {
        uuid user_id PK,FK
        varchar theme
        jsonb notification_preferences
    }
    refresh_tokens {
        uuid id PK
        uuid user_id FK
        varchar token_hash UK
        uuid family_id
        timestamptz expires_at
        timestamptz revoked_at
        uuid replaced_by_id FK
        timestamptz created_at
        text user_agent
    }
    audit_logs {
        uuid id PK
        uuid actor_user_id FK
        varchar action
        varchar entity_type
        uuid entity_id
        jsonb details
        timestamptz created_at
    }
    topics {
        uuid id PK
        varchar name UK
        varchar slug UK
    }
    problems {
        uuid id PK
        varchar slug UK
        varchar title
        text statement_md
        varchar difficulty
        text input_format
        text output_format
        text constraints
        text explanation
        int time_limit_ms
        int memory_limit_kb
        boolean is_published
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    problem_topics {
        uuid problem_id PK,FK
        uuid topic_id PK,FK
    }
    test_cases {
        uuid id PK
        uuid problem_id FK
        text input
        text expected_output
        boolean is_sample
        int position
    }
    languages {
        uuid id PK
        varchar name UK
        varchar slug UK
        int judge0_language_id UK
        boolean is_enabled
    }
    problem_templates {
        uuid problem_id PK,FK
        uuid language_id PK,FK
        text starter_code
    }
    bookmarks {
        uuid user_id PK,FK
        uuid problem_id PK,FK
        timestamptz created_at
    }
    submissions {
        uuid id PK
        uuid user_id FK
        uuid problem_id FK
        uuid language_id FK
        text source_code
        varchar status
        varchar verdict
        int time_ms
        int memory_kb
        int passed_count
        int total_count
        uuid contest_id FK
        timestamptz created_at
        timestamptz judged_at
    }
    submission_test_results {
        uuid id PK
        uuid submission_id FK
        uuid test_case_id FK
        varchar verdict
        int time_ms
        int memory_kb
    }
    point_events {
        uuid id PK
        uuid user_id FK
        uuid problem_id FK
        int points
        varchar reason
        timestamptz created_at
    }
    user_stats {
        uuid user_id PK,FK
        int problems_solved
        int easy_solved
        int medium_solved
        int hard_solved
        int practice_points
        int current_streak
        int longest_streak
        int current_rating
        date last_active_date
    }
    daily_activity {
        uuid user_id PK,FK
        date activity_date PK
        int submissions_count
        int solved_count
    }
    achievements {
        uuid id PK
        varchar code UK
        varchar name
        text description
        jsonb criteria
    }
    user_achievements {
        uuid user_id PK,FK
        uuid achievement_id PK,FK
        timestamptz earned_at
    }
    contests {
        uuid id PK
        varchar title
        varchar slug UK
        text description
        varchar type
        timestamptz start_time
        timestamptz end_time
        int duration_minutes
        boolean is_rated
        timestamptz finalized_at
        uuid created_by FK
        timestamptz created_at
    }
    contest_problems {
        uuid contest_id PK,FK
        uuid problem_id PK,FK
        int points
        int position
    }
    contest_registrations {
        uuid contest_id PK,FK
        uuid user_id PK,FK
        timestamptz registered_at
    }
    contest_attempts {
        uuid id PK
        uuid contest_id FK
        uuid user_id FK
        timestamptz started_at
        timestamptz deadline_at
        timestamptz ended_at
        int score
        int penalty_seconds
    }
    contest_results {
        uuid contest_id PK,FK
        uuid user_id PK,FK
        int final_rank
        int score
        int penalty_seconds
    }
    rating_history {
        uuid id PK
        uuid user_id FK
        uuid contest_id FK
        int old_rating
        int new_rating
        int delta
        int final_rank
        timestamptz created_at
    }
    aptitude_categories {
        uuid id PK
        varchar name
        varchar slug UK
        uuid parent_id FK
    }
    aptitude_questions {
        uuid id PK
        uuid category_id FK
        text question_md
        varchar difficulty
        text explanation
        varchar source_reference
        boolean is_published
    }
    aptitude_options {
        uuid id PK
        uuid question_id FK
        varchar label
        text option_text
        boolean is_correct
    }
    placement_tracks {
        uuid id PK
        varchar slug UK
        varchar name
        text description
    }
    track_sections {
        uuid id PK
        uuid track_id FK
        varchar title
        int position
        int question_count
        int time_limit_minutes
    }
    track_section_questions {
        uuid section_id PK,FK
        uuid question_id PK,FK
    }
    aptitude_attempts {
        uuid id PK
        uuid user_id FK
        varchar mode
        uuid track_id FK
        uuid category_id FK
        timestamptz started_at
        timestamptz deadline_at
        timestamptz submitted_at
        int score
        numeric accuracy
    }
    aptitude_responses {
        uuid attempt_id PK,FK
        uuid question_id PK,FK
        uuid selected_option_id FK
        int position
        boolean is_correct
        int time_spent_seconds
    }
```

---

## Domain 1: Identity & Auth

### `users`
- **Purpose**: Core user account credentials, identity, role, timezone, soft-anonymization timestamp, and account status.
- **Account Deletion Policy**: **ANONYMIZE** on account deletion (set `deleted_at = now()`, `is_active = false`, scrub `email` / `username` / `avatar_url`, and revoke all `refresh_tokens`), while preserving `submissions` and `contest_results` for historical/contest integrity. Scrubbed `username` values must remain compliant with `^[A-Za-z0-9_]{3,32}$` (e.g., `deleted_<16_hex_chars>`). Hard deletes are admin-only and out of scope.
- **Primary Key**: `id`
- **Unique Indexes** *(explicitly created as functional unique indexes on `lower(...)`, not table constraints)*:
  - `uq_users_username_lower`: `CREATE UNIQUE INDEX uq_users_username_lower ON users (lower(username))`
  - `uq_users_email_lower`: `CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email))`
- **Check Constraints**:
  - `username ~ '^[A-Za-z0-9_]{3,32}$'`
  - `role IN ('user', 'admin')`
- **Relationships**: 1:1 with `user_settings`, `user_stats`; 1:N with `refresh_tokens`, `submissions`, `point_events`, `daily_activity`, `user_achievements`, `bookmarks`, `contest_registrations`, `contest_attempts`, `contest_results`, `rating_history`, `aptitude_attempts`, `audit_logs`, `problems` (created), `contests` (created).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `username` | `varchar(32)` | NO | — | Case-insensitive unique via `uq_users_username_lower`; `^[A-Za-z0-9_]{3,32}$` |
| `email` | `varchar(255)` | NO | — | Case-insensitive unique via `uq_users_email_lower` |
| `password_hash` | `text` | NO | — | Argon2id encoded hash |
| `role` | `varchar(16)` | NO | `'user'` | `'user' \| 'admin'` |
| `avatar_url` | `text` | YES | `NULL` | Optional profile image URL |
| `timezone` | `varchar(64)` | NO | `'UTC'` | IANA timezone name; `daily_activity.activity_date` and streaks are computed in this timezone |
| `is_email_verified` | `boolean` | NO | `false` | Activated in Phase 2b |
| `is_active` | `boolean` | NO | `true` | Soft disable / ban / anonymization flag |
| `created_at` | `timestamptz` | NO | `now()` | UTC |
| `last_login_at` | `timestamptz` | YES | `NULL` | Updated on successful login |
| `deleted_at` | `timestamptz` | YES | `NULL` | Populated when account is anonymized |

### `user_settings`
- **Purpose**: Per-user UI theme and notification preferences.
- **Primary Key**: `user_id`
- **Foreign Keys**: `user_id` -> `users(id)` `ON DELETE CASCADE`
- **Relationships**: 1:1 with `users`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | `uuid` | NO | — | PK, FK -> `users(id)` |
| `theme` | `varchar(16)` | NO | `'system'` | e.g. `'light' \| 'dark' \| 'system'` |
| `notification_preferences` | `jsonb` | NO | `'{}'::jsonb` | Structured user alert settings |

### `refresh_tokens`
- **Purpose**: Tracks rotated opaque refresh token hashes and token families to support session revocation and reuse detection.
- **Primary Key**: `id`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `replaced_by_id` -> `refresh_tokens(id)` `ON DELETE SET NULL`
- **Unique Constraints**: `UNIQUE (token_hash)`
- **Indexes**: `idx_refresh_tokens_user_id (user_id)`, `idx_refresh_tokens_family_id (family_id)`, `idx_refresh_tokens_replaced_by_id (replaced_by_id)`, `idx_refresh_tokens_expires_at (expires_at)`
- **Relationships**: N:1 to `users`; self-referential rotation chain via `replaced_by_id`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `user_id` | `uuid` | NO | — | FK -> `users(id)` |
| `token_hash` | `varchar(64)` | NO | — | SHA-256 hex digest of opaque token |
| `family_id` | `uuid` | NO | — | Shared across rotations of one login session |
| `expires_at` | `timestamptz` | NO | — | UTC expiry (`+14 days`) |
| `revoked_at` | `timestamptz` | YES | `NULL` | Set on rotation, logout, password change, or reuse |
| `replaced_by_id` | `uuid` | YES | `NULL` | FK -> `refresh_tokens(id)` |
| `created_at` | `timestamptz` | NO | `now()` | UTC |
| `user_agent` | `text` | YES | `NULL` | Client device metadata |

### `audit_logs`
- **Purpose**: Immutable record of administrative and security-sensitive actions.
- **Primary Key**: `id`
- **Foreign Keys**: `actor_user_id` -> `users(id)` `ON DELETE SET NULL`
- **Indexes**: `idx_audit_logs_actor_created (actor_user_id, created_at DESC)`, `idx_audit_logs_entity (entity_type, entity_id)`
- **Relationships**: N:1 (optional) to `users`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `actor_user_id` | `uuid` | YES | `NULL` | FK -> `users(id)` (`NULL` if system or deleted user) |
| `action` | `varchar(64)` | NO | — | e.g. `'problem.publish'`, `'token.reuse_detected'` |
| `entity_type` | `varchar(64)` | NO | — | Target table/domain name |
| `entity_id` | `uuid` | YES | `NULL` | Target entity UUID |
| `details` | `jsonb` | NO | `'{}'::jsonb` | Non-secret contextual payload (renamed from `metadata`) |
| `created_at` | `timestamptz` | NO | `now()` | UTC |

---

## Domain 2: Problems & Test Cases

### `topics`
- **Purpose**: Algorithmic topic tags (e.g., Arrays, Dynamic Programming, Graphs).
- **Primary Key**: `id`
- **Unique Constraints**: `UNIQUE (name)`, `UNIQUE (slug)`
- **Relationships**: M:N with `problems` via `problem_topics`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `name` | `varchar(64)` | NO | — | Unique display name |
| `slug` | `varchar(64)` | NO | — | Unique URL slug |

### `problems`
- **Purpose**: Coding problem statements, limits, visibility, and authoring metadata.
- **Primary Key**: `id`
- **Foreign Keys**: `created_by` -> `users(id)` `ON DELETE SET NULL`
- **Unique Constraints**: `UNIQUE (slug)`
- **Check Constraints**: `difficulty IN ('easy', 'medium', 'hard')`, `time_limit_ms > 0`, `memory_limit_kb > 0`
- **Indexes**: `idx_problems_difficulty_published (difficulty, is_published)`, `idx_problems_created_by (created_by)`
- **Relationships**: N:1 (optional) to `users`; M:N with `topics` via `problem_topics`; 1:N with `test_cases`, `problem_templates`, `submissions`, `point_events`, `bookmarks`, `contest_problems`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `slug` | `varchar(128)` | NO | — | Unique URL identifier |
| `title` | `varchar(200)` | NO | — | Problem title |
| `statement_md` | `text` | NO | — | Markdown problem description |
| `difficulty` | `varchar(16)` | NO | — | `'easy' \| 'medium' \| 'hard'` |
| `input_format` | `text` | NO | `''` | Markdown input spec |
| `output_format` | `text` | NO | `''` | Markdown output spec |
| `constraints` | `text` | NO | `''` | Markdown bounds/constraints |
| `explanation` | `text` | YES | `NULL` | Editorial/sample explanation |
| `time_limit_ms` | `integer` | NO | `2000` | Execution time cap in ms |
| `memory_limit_kb` | `integer` | NO | `262144` | Memory cap in KB (256 MB default) |
| `is_published` | `boolean` | NO | `false` | Publicly visible only when `true` |
| `created_by` | `uuid` | YES | `NULL` | FK -> `users(id)` |
| `created_at` | `timestamptz` | NO | `now()` | UTC |
| `updated_at` | `timestamptz` | NO | `now()` | UTC |

### `problem_topics`
- **Purpose**: Join table linking problems and topics.
- **Primary Key**: Composite `(problem_id, topic_id)`
- **Foreign Keys**:
  - `problem_id` -> `problems(id)` `ON DELETE CASCADE`
  - `topic_id` -> `topics(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_problem_topics_topic_id (topic_id)` (`problem_id` is covered by the composite PK leading column).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `problem_id` | `uuid` | NO | — | Composite PK, FK -> `problems(id)` |
| `topic_id` | `uuid` | NO | — | Composite PK, FK -> `topics(id)` |

### `test_cases`
- **Purpose**: Sample and hidden input/expected output pairs for a problem. Hidden rows (`is_sample = false`) never leave the backend.
- **Primary Key**: `id`
- **Foreign Keys**: `problem_id` -> `problems(id)` `ON DELETE CASCADE`
- **Unique Constraints**: `UNIQUE (problem_id, position)`
- **Indexes**: `idx_test_cases_problem_sample (problem_id, is_sample, position)`
- **Relationships**: N:1 to `problems`; 1:N to `submission_test_results`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `problem_id` | `uuid` | NO | — | FK -> `problems(id)` |
| `input` | `text` | NO | — | Stdin passed to Judge0 |
| `expected_output` | `text` | NO | — | Expected stdout |
| `is_sample` | `boolean` | NO | `false` | Only `true` rows exposed publicly |
| `position` | `integer` | NO | — | 1-based execution order |

### `languages`
- **Purpose**: Supported programming languages mapped to Judge0 language IDs.
- **Primary Key**: `id`
- **Unique Constraints**: `UNIQUE (name)`, `UNIQUE (slug)`, `UNIQUE (judge0_language_id)`
- **Relationships**: 1:N with `problem_templates`, `submissions`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `name` | `varchar(64)` | NO | — | e.g. `'Python 3.11'`, `'C++ 17'` |
| `slug` | `varchar(32)` | NO | — | e.g. `'python'`, `'cpp'` |
| `judge0_language_id` | `integer` | NO | — | External Judge0 language ID |
| `is_enabled` | `boolean` | NO | `true` | Admin toggle |

### `problem_templates`
- **Purpose**: Language-specific starter code shown in Monaco Editor for a problem.
- **Primary Key**: Composite `(problem_id, language_id)`
- **Foreign Keys**:
  - `problem_id` -> `problems(id)` `ON DELETE CASCADE`
  - `language_id` -> `languages(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_problem_templates_language_id (language_id)` (`problem_id` covered by composite PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `problem_id` | `uuid` | NO | — | Composite PK, FK -> `problems(id)` |
| `language_id` | `uuid` | NO | — | Composite PK, FK -> `languages(id)` |
| `starter_code` | `text` | NO | `''` | Initial editor content |

### `bookmarks`
- **Purpose**: User-bookmarked coding problems for later practice.
- **Primary Key**: Composite `(user_id, problem_id)`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `problem_id` -> `problems(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_bookmarks_problem_id (problem_id)` (`user_id` covered by composite PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | `uuid` | NO | — | Composite PK, FK -> `users(id)` |
| `problem_id` | `uuid` | NO | — | Composite PK, FK -> `problems(id)` |
| `created_at` | `timestamptz` | NO | `now()` | UTC |

---

## Domain 3: Submissions

### `submissions`
- **Purpose**: Persistent official code submissions (never created by "Run"). Tracks judging status, final verdict, resource usage, and optional contest association.
- **Primary Key**: `id`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `problem_id` -> `problems(id)` `ON DELETE RESTRICT`
  - `language_id` -> `languages(id)` `ON DELETE RESTRICT`
  - `contest_id` -> `contests(id)` `ON DELETE SET NULL`
  - `(contest_id, problem_id)` -> `contest_problems(contest_id, problem_id)` `MATCH SIMPLE` `ON DELETE RESTRICT` (allows `contest_id IS NULL` for practice submissions; enforces that contest submissions target a problem belonging to that contest)
- **Check Constraints**:
  - `status IN ('pending', 'running', 'completed', 'system_error')`
  - `verdict IS NULL OR verdict IN ('accepted', 'wrong_answer', 'time_limit_exceeded', 'memory_limit_exceeded', 'runtime_error', 'compilation_error')`
  - `(status = 'completed' AND verdict IS NOT NULL) OR (status <> 'completed' AND verdict IS NULL)`
  - `length(source_code) <= 65536`
- **Indexes**:
  - `idx_submissions_user_created (user_id, created_at DESC)`
  - `idx_submissions_problem_user (problem_id, user_id)`
  - `idx_submissions_contest_user (contest_id, user_id)`
  - `idx_submissions_contest_problem (contest_id, problem_id)`
  - `idx_submissions_language_id (language_id)`
  - `idx_submissions_status_created (status, created_at)` (supports stuck-submission cleanup job)
- **Relationships**: N:1 to `users`, `problems`, `languages`, `contests` (optional); 1:N to `submission_test_results`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `user_id` | `uuid` | NO | — | FK -> `users(id)` |
| `problem_id` | `uuid` | NO | — | FK -> `problems(id)` |
| `language_id` | `uuid` | NO | — | FK -> `languages(id)` |
| `source_code` | `text` | NO | — | Private to submitting user |
| `status` | `varchar(20)` | NO | `'pending'` | `'pending' \| 'running' \| 'completed' \| 'system_error'` |
| `verdict` | `varchar(32)` | YES | `NULL` | `NULL` until `completed`; never set on `system_error` |
| `time_ms` | `integer` | YES | `NULL` | Max/aggregate runtime in ms |
| `memory_kb` | `integer` | YES | `NULL` | Max memory in KB |
| `passed_count` | `integer` | NO | `0` | Passed test cases |
| `total_count` | `integer` | NO | `0` | Total test cases evaluated |
| `contest_id` | `uuid` | YES | `NULL` | FK -> `contests(id)`; `NULL` for practice |
| `created_at` | `timestamptz` | NO | `now()` | UTC |
| `judged_at` | `timestamptz` | YES | `NULL` | UTC completion time |

### `submission_test_results`
- **Purpose**: Per-test-case execution metrics for a submission. **Never stores expected or actual output for hidden test cases.**
- **Primary Key**: `id`
- **Foreign Keys**:
  - `submission_id` -> `submissions(id)` `ON DELETE CASCADE`
  - `test_case_id` -> `test_cases(id)` `ON DELETE SET NULL`
- **Check Constraints**: `verdict IN ('accepted', 'wrong_answer', 'time_limit_exceeded', 'memory_limit_exceeded', 'runtime_error', 'compilation_error')`
- **Indexes**: `idx_submission_test_results_submission_id (submission_id)`, `idx_submission_test_results_test_case_id (test_case_id)`
- **Relationships**: N:1 to `submissions` and `test_cases`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `submission_id` | `uuid` | NO | — | FK -> `submissions(id)` |
| `test_case_id` | `uuid` | YES | `NULL` | FK -> `test_cases(id)` |
| `verdict` | `varchar(32)` | NO | — | Per-case verdict |
| `time_ms` | `integer` | YES | `NULL` | Execution time in ms |
| `memory_kb` | `integer` | YES | `NULL` | Memory usage in KB |

---

## Domain 4: Progress & Gamification

### `point_events`
- **Purpose**: Ledger of practice points (`Easy = 10`, `Medium = 25`, `Hard = 50`). Database uniqueness guarantees points are awarded at most once per user per problem.
- **Primary Key**: `id`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `problem_id` -> `problems(id)` `ON DELETE RESTRICT`
- **Unique Constraints**: `UNIQUE (user_id, problem_id)`
- **Indexes**: `idx_point_events_problem_id (problem_id)`, `idx_point_events_user_created (user_id, created_at DESC)`
- **Relationships**: N:1 to `users` and `problems`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `user_id` | `uuid` | NO | — | FK -> `users(id)` |
| `problem_id` | `uuid` | NO | — | FK -> `problems(id)` |
| `points` | `integer` | NO | — | `10` (easy), `25` (medium), `50` (hard) |
| `reason` | `varchar(64)` | NO | `'first_accepted_solve'` | Award reason |
| `created_at` | `timestamptz` | NO | `now()` | UTC |

### `user_stats`
- **Purpose**: Materialized/cached summary counters and current rating for fast profile and leaderboard queries. **This table is a cache and is fully recomputable from source tables** (`submissions`, `point_events`, `daily_activity`, `rating_history`).
- **Primary Key**: `user_id`
- **Foreign Keys**: `user_id` -> `users(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_user_stats_practice_points (practice_points DESC)`, `idx_user_stats_current_rating (current_rating DESC)`
- **Relationships**: 1:1 with `users`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | `uuid` | NO | — | PK, FK -> `users(id)` |
| `problems_solved` | `integer` | NO | `0` | Distinct solved problems |
| `easy_solved` | `integer` | NO | `0` | Distinct easy solves |
| `medium_solved` | `integer` | NO | `0` | Distinct medium solves |
| `hard_solved` | `integer` | NO | `0` | Distinct hard solves |
| `practice_points` | `integer` | NO | `0` | Sum of `point_events.points` |
| `current_streak` | `integer` | NO | `0` | Consecutive active days (in `users.timezone`) |
| `longest_streak` | `integer` | NO | `0` | Peak consecutive active days (in `users.timezone`) |
| `current_rating` | `integer` | NO | `1200` | Initial contest rating `1200` |
| `last_active_date` | `date` | YES | `NULL` | Date of last qualifying activity (in `users.timezone`) |

### `daily_activity`
- **Purpose**: Daily activity rollup (computed in each user's `users.timezone`, defaulting to `'UTC'`) used to render contribution heatmaps and calculate streaks.
- **Primary Key**: Composite `(user_id, activity_date)`
- **Foreign Keys**: `user_id` -> `users(id)` `ON DELETE CASCADE`
- **Indexes**: Covered by PK `(user_id, activity_date)`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | `uuid` | NO | — | Composite PK, FK -> `users(id)` |
| `activity_date` | `date` | NO | — | Composite PK (user's local date in `users.timezone`) |
| `submissions_count` | `integer` | NO | `0` | Total submissions on that date |
| `solved_count` | `integer` | NO | `0` | Accepted solves on that date |

### `achievements`
- **Purpose**: Catalog of earnable platform badges and their rule metadata.
- **Primary Key**: `id`
- **Unique Constraints**: `UNIQUE (code)`
- **Relationships**: M:N with `users` via `user_achievements`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `code` | `varchar(64)` | NO | — | Unique machine code (e.g. `'FIRST_SOLVE'`) |
| `name` | `varchar(120)` | NO | — | Display title |
| `description` | `text` | NO | — | User-facing description |
| `criteria` | `jsonb` | NO | `'{}'::jsonb` | Rule definition payload |

### `user_achievements`
- **Purpose**: Records which achievements each user has earned and when.
- **Primary Key**: Composite `(user_id, achievement_id)`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `achievement_id` -> `achievements(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_user_achievements_achievement_id (achievement_id)` (`user_id` covered by PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | `uuid` | NO | — | Composite PK, FK -> `users(id)` |
| `achievement_id` | `uuid` | NO | — | Composite PK, FK -> `achievements(id)` |
| `earned_at` | `timestamptz` | NO | `now()` | UTC |

---

## Domain 5: Contests & Rating

### `contests`
- **Purpose**: Scheduled and anytime coding contests, timing windows, rated status, and finalization state.
- **Primary Key**: `id`
- **Foreign Keys**: `created_by` -> `users(id)` `ON DELETE SET NULL`
- **Unique Constraints**: `UNIQUE (slug)`
- **Check Constraints**: `type IN ('scheduled', 'anytime')`, `duration_minutes > 0`, `end_time IS NULL OR start_time IS NULL OR end_time > start_time`, `type <> 'scheduled' OR (start_time IS NOT NULL AND end_time IS NOT NULL)`
- **Indexes**: `idx_contests_type_start (type, start_time)`, `idx_contests_created_by (created_by)`
- **Relationships**: N:1 (optional) to `users`; 1:N to `contest_problems`, `contest_registrations`, `contest_attempts`, `contest_results`, `rating_history`, `submissions`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `title` | `varchar(200)` | NO | — | Contest title |
| `slug` | `varchar(128)` | NO | — | Unique URL slug |
| `description` | `text` | NO | `''` | Contest rules/overview |
| `type` | `varchar(16)` | NO | — | `'scheduled' \| 'anytime'` |
| `start_time` | `timestamptz` | YES | `NULL` | UTC start window |
| `end_time` | `timestamptz` | YES | `NULL` | UTC end window |
| `duration_minutes` | `integer` | NO | — | Attempt duration |
| `is_rated` | `boolean` | NO | `false` | Only `true` updates ratings |
| `finalized_at` | `timestamptz` | YES | `NULL` | `NULL` until rankings/ratings finalized |
| `created_by` | `uuid` | YES | `NULL` | FK -> `users(id)` |
| `created_at` | `timestamptz` | NO | `now()` | UTC |

### `contest_problems`
- **Purpose**: Problems included in a contest, their point value, and display order.
- **Primary Key**: Composite `(contest_id, problem_id)`
- **Foreign Keys**:
  - `contest_id` -> `contests(id)` `ON DELETE CASCADE`
  - `problem_id` -> `problems(id)` `ON DELETE RESTRICT`
- **Unique Constraints**: `UNIQUE (contest_id, position)`
- **Indexes**: `idx_contest_problems_problem_id (problem_id)` (`contest_id` covered by PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `contest_id` | `uuid` | NO | — | Composite PK, FK -> `contests(id)` |
| `problem_id` | `uuid` | NO | — | Composite PK, FK -> `problems(id)` |
| `points` | `integer` | NO | — | Contest problem score weight |
| `position` | `integer` | NO | — | Order within contest |

### `contest_registrations`
- **Purpose**: Tracks users registered for a contest.
- **Primary Key**: Composite `(contest_id, user_id)`
- **Foreign Keys**:
  - `contest_id` -> `contests(id)` `ON DELETE CASCADE`
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_contest_registrations_user_id (user_id)` (`contest_id` covered by PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `contest_id` | `uuid` | NO | — | Composite PK, FK -> `contests(id)` |
| `user_id` | `uuid` | NO | — | Composite PK, FK -> `users(id)` |
| `registered_at` | `timestamptz` | NO | `now()` | UTC |

### `contest_attempts`
- **Purpose**: Tracks an active/completed user participation window in a contest, including server-enforced `deadline_at`, running score, and penalty seconds.
- **Primary Key**: `id`
- **Foreign Keys**:
  - `contest_id` -> `contests(id)` `ON DELETE CASCADE`
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
- **Unique Constraints**: `UNIQUE (contest_id, user_id)` *(Provisional — see `DECISION_LOG.md` `OPEN-003` regarding one vs multiple attempts on `anytime` contests)*
- **Indexes**: `idx_contest_attempts_user_id (user_id)`, `idx_contest_attempts_contest_score (contest_id, score DESC, penalty_seconds ASC)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `contest_id` | `uuid` | NO | — | FK -> `contests(id)` |
| `user_id` | `uuid` | NO | — | FK -> `users(id)` |
| `started_at` | `timestamptz` | NO | `now()` | Server UTC timestamp |
| `deadline_at` | `timestamptz` | NO | — | Server-computed hard cutoff |
| `ended_at` | `timestamptz` | YES | `NULL` | Early finish timestamp if submitted/ended |
| `score` | `integer` | NO | `0` | Current contest score |
| `penalty_seconds` | `integer` | NO | `0` | Cumulative time/wrong-attempt penalty |

### `contest_results`
- **Purpose**: Immutable finalized standings for a contest after `contests.finalized_at` is set.
- **Primary Key**: Composite `(contest_id, user_id)`
- **Foreign Keys**:
  - `contest_id` -> `contests(id)` `ON DELETE CASCADE`
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_contest_results_user_id (user_id)`, `idx_contest_results_rank (contest_id, final_rank ASC)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `contest_id` | `uuid` | NO | — | Composite PK, FK -> `contests(id)` |
| `user_id` | `uuid` | NO | — | Composite PK, FK -> `users(id)` |
| `final_rank` | `integer` | NO | — | 1-based rank |
| `score` | `integer` | NO | — | Final score |
| `penalty_seconds` | `integer` | NO | — | Final penalty seconds |

### `rating_history`
- **Purpose**: Per-contest rating change ledger for rated contests. Source of truth for rating graphs and `user_stats.current_rating`.
- **Primary Key**: `id`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `contest_id` -> `contests(id)` `ON DELETE CASCADE`
- **Unique Constraints**: `UNIQUE (user_id, contest_id)`
- **Indexes**: `idx_rating_history_user_created (user_id, created_at)`, `idx_rating_history_contest_id (contest_id)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `user_id` | `uuid` | NO | — | FK -> `users(id)` |
| `contest_id` | `uuid` | NO | — | FK -> `contests(id)` |
| `old_rating` | `integer` | NO | — | Rating before contest |
| `new_rating` | `integer` | NO | — | Rating after contest |
| `delta` | `integer` | NO | — | `new_rating - old_rating` |
| `final_rank` | `integer` | NO | — | Rank in contest |
| `created_at` | `timestamptz` | NO | `now()` | UTC |

---

## Domain 6: Aptitude & Placement

### `aptitude_categories`
- **Purpose**: Hierarchical aptitude taxonomy (top-level: Quantitative, Logical, Verbal -> subtopics).
- **Primary Key**: `id`
- **Foreign Keys**: `parent_id` -> `aptitude_categories(id)` `ON DELETE CASCADE`
- **Unique Constraints**: `UNIQUE (slug)`
- **Indexes**: `idx_aptitude_categories_parent_id (parent_id)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `name` | `varchar(120)` | NO | — | Category or topic name |
| `slug` | `varchar(120)` | NO | — | Unique URL slug |
| `parent_id` | `uuid` | YES | `NULL` | Self-FK -> `aptitude_categories(id)` |

### `aptitude_questions`
- **Purpose**: Multiple-choice aptitude questions with difficulty, explanation, and publication state.
- **Primary Key**: `id`
- **Foreign Keys**: `category_id` -> `aptitude_categories(id)` `ON DELETE RESTRICT`
- **Check Constraints**: `difficulty IN ('easy', 'medium', 'hard')`
- **Indexes**: `idx_aptitude_questions_category_published (category_id, is_published)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `category_id` | `uuid` | NO | — | FK -> `aptitude_categories(id)` |
| `question_md` | `text` | NO | — | Markdown question prompt |
| `difficulty` | `varchar(16)` | NO | — | `'easy' \| 'medium' \| 'hard'` |
| `explanation` | `text` | YES | `NULL` | Solution walkthrough (revealed after submit) |
| `source_reference` | `varchar(255)` | YES | `NULL` | Original attribution/tag |
| `is_published` | `boolean` | NO | `false` | Publicly visible when `true` |

### `aptitude_options`
- **Purpose**: Answer choices for an aptitude question. **`is_correct` must NEVER be sent to clients before the user's attempt is submitted (`submitted_at IS NOT NULL`).**
- **Primary Key**: `id`
- **Foreign Keys**: `question_id` -> `aptitude_questions(id)` `ON DELETE CASCADE`
- **Unique Constraints**: `UNIQUE (question_id, label)`
- **Partial Unique Index**: `uq_aptitude_options_one_correct` on `(question_id) WHERE is_correct = true` (guarantees at most one correct option per question at the DB level; "at least one" correct option is enforced by the service layer when publishing/updating questions).
- **Indexes**: `idx_aptitude_options_question_id (question_id)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `question_id` | `uuid` | NO | — | FK -> `aptitude_questions(id)` |
| `label` | `varchar(8)` | NO | — | e.g. `'A'`, `'B'`, `'C'`, `'D'` |
| `option_text` | `text` | NO | — | Option body |
| `is_correct` | `boolean` | NO | `false` | Server-only until attempt submitted |

### `placement_tracks`
- **Purpose**: Structured company/general placement tracks (e.g., TCS NQT, Infosys Specialist Programmer, Infosys Digital Specialist Engineer, General Placement Prep).
- **Primary Key**: `id`
- **Unique Constraints**: `UNIQUE (slug)`
- **Relationships**: 1:N with `track_sections`, `aptitude_attempts`.

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `slug` | `varchar(128)` | NO | — | Unique URL slug |
| `name` | `varchar(160)` | NO | — | Track display name |
| `description` | `text` | NO | `''` | Track overview |

### `track_sections`
- **Purpose**: Ordered sections within a placement track, each with question count and time limit.
- **Primary Key**: `id`
- **Foreign Keys**: `track_id` -> `placement_tracks(id)` `ON DELETE CASCADE`
- **Unique Constraints**: `UNIQUE (track_id, position)`
- **Check Constraints**: `question_count > 0`, `time_limit_minutes > 0`
- **Indexes**: `idx_track_sections_track_id (track_id)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `track_id` | `uuid` | NO | — | FK -> `placement_tracks(id)` |
| `title` | `varchar(160)` | NO | — | Section title |
| `position` | `integer` | NO | — | 1-based section order |
| `question_count` | `integer` | NO | — | Target question count |
| `time_limit_minutes` | `integer` | NO | — | Section timer |

### `track_section_questions`
- **Purpose**: Maps curated aptitude questions to specific placement track sections.
- **Primary Key**: Composite `(section_id, question_id)`
- **Foreign Keys**:
  - `section_id` -> `track_sections(id)` `ON DELETE CASCADE`
  - `question_id` -> `aptitude_questions(id)` `ON DELETE CASCADE`
- **Indexes**: `idx_track_section_questions_question_id (question_id)` (`section_id` covered by PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `section_id` | `uuid` | NO | — | Composite PK, FK -> `track_sections(id)` |
| `question_id` | `uuid` | NO | — | Composite PK, FK -> `aptitude_questions(id)` |

### `aptitude_attempts`
- **Purpose**: Tracks a user's timed or untimed aptitude test session for a track or category.
- **Primary Key**: `id`
- **Foreign Keys**:
  - `user_id` -> `users(id)` `ON DELETE CASCADE`
  - `track_id` -> `placement_tracks(id)` `ON DELETE SET NULL`
  - `category_id` -> `aptitude_categories(id)` `ON DELETE SET NULL`
- **Check Constraints**: `mode IN ('timed', 'untimed')`, `(mode = 'timed' AND deadline_at IS NOT NULL) OR (mode = 'untimed' AND deadline_at IS NULL)`
- **Indexes**: `idx_aptitude_attempts_user_started (user_id, started_at DESC)`, `idx_aptitude_attempts_track_id (track_id)`, `idx_aptitude_attempts_category_id (category_id)`

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid` | NO | `gen_random_uuid()` | PK |
| `user_id` | `uuid` | NO | — | FK -> `users(id)` |
| `mode` | `varchar(16)` | NO | — | `'timed' \| 'untimed'` |
| `track_id` | `uuid` | YES | `NULL` | FK -> `placement_tracks(id)` |
| `category_id` | `uuid` | YES | `NULL` | FK -> `aptitude_categories(id)` |
| `started_at` | `timestamptz` | NO | `now()` | UTC |
| `deadline_at` | `timestamptz` | YES | `NULL` | `NULL` when `mode = 'untimed'` |
| `submitted_at` | `timestamptz` | YES | `NULL` | UTC submission time |
| `score` | `integer` | YES | `NULL` | Computed on submit |
| `accuracy` | `numeric(5,2)` | YES | `NULL` | Percentage `0.00`–`100.00` |

### `aptitude_responses`
- **Purpose**: User's selected option, display order, and timing per question within an aptitude attempt. All response rows for an attempt are pre-created when the attempt starts (`selected_option_id = NULL`), so the server knows deterministically which questions belong to the attempt and in what order.
- **Primary Key**: Composite `(attempt_id, question_id)`
- **Foreign Keys**:
  - `attempt_id` -> `aptitude_attempts(id)` `ON DELETE CASCADE`
  - `question_id` -> `aptitude_questions(id)` `ON DELETE RESTRICT`
  - `selected_option_id` -> `aptitude_options(id)` `ON DELETE SET NULL`
- **Unique Constraints**: `UNIQUE (attempt_id, position)`
- **Check Constraints**: `position > 0`, `time_spent_seconds >= 0`
- **Indexes**: `idx_aptitude_responses_question_id (question_id)`, `idx_aptitude_responses_selected_option_id (selected_option_id)` (`attempt_id` covered by PK).

| Column | PostgreSQL Type | Nullable | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `attempt_id` | `uuid` | NO | — | Composite PK, FK -> `aptitude_attempts(id)` |
| `question_id` | `uuid` | NO | — | Composite PK, FK -> `aptitude_questions(id)` |
| `selected_option_id` | `uuid` | YES | `NULL` | FK -> `aptitude_options(id)` (`NULL` if unanswered/skipped) |
| `position` | `integer` | NO | — | 1-based question order within the attempt |
| `is_correct` | `boolean` | YES | `NULL` | Populated on submit |
| `time_spent_seconds` | `integer` | NO | `0` | Client-reported active seconds |

---

## Indexing Strategy & Foreign Key Coverage

### High-Priority Query Indexes
1. `submissions (user_id, created_at DESC)` — user submission history & profile feed.
2. `submissions (problem_id, user_id)` — problem-specific user submission list & solved status checks.
3. `submissions (contest_id, user_id)` — contest submission history & scoreboard aggregation.
4. `problems (difficulty, is_published)` — problem catalog filtering by difficulty for published problems.
5. `problem_topics (topic_id)` — reverse lookup of problems by topic tag.
6. `contest_registrations (user_id)` — listing contests a user has registered for.
7. `rating_history (user_id, created_at)` — rendering a user's chronological rating chart.

### Complete Foreign Key Index Matrix
PostgreSQL does **not** automatically index foreign keys. Every FK column below is accounted for either as the leading column of a PK/unique index or via an explicit B-tree index:

| Table | Foreign Key Column(s) | Covering Index |
| :--- | :--- | :--- |
| `user_settings` | `user_id` | PK `(user_id)` |
| `refresh_tokens` | `user_id`, `replaced_by_id` | `idx_refresh_tokens_user_id`, `idx_refresh_tokens_replaced_by_id` |
| `audit_logs` | `actor_user_id` | `idx_audit_logs_actor_created (actor_user_id, created_at DESC)` |
| `problems` | `created_by` | `idx_problems_created_by` |
| `problem_topics` | `problem_id`, `topic_id` | PK `(problem_id, topic_id)`, `idx_problem_topics_topic_id` |
| `test_cases` | `problem_id` | `UNIQUE (problem_id, position)` + `idx_test_cases_problem_sample` |
| `problem_templates` | `problem_id`, `language_id` | PK `(problem_id, language_id)`, `idx_problem_templates_language_id` |
| `bookmarks` | `user_id`, `problem_id` | PK `(user_id, problem_id)`, `idx_bookmarks_problem_id` |
| `submissions` | `user_id`, `problem_id`, `language_id`, `contest_id`, `(contest_id, problem_id)` | `idx_submissions_user_created`, `idx_submissions_problem_user`, `idx_submissions_language_id`, `idx_submissions_contest_user`, `idx_submissions_contest_problem` |
| `submission_test_results` | `submission_id`, `test_case_id` | `idx_submission_test_results_submission_id`, `idx_submission_test_results_test_case_id` |
| `point_events` | `user_id`, `problem_id` | `UNIQUE (user_id, problem_id)`, `idx_point_events_problem_id` |
| `user_stats` | `user_id` | PK `(user_id)` |
| `daily_activity` | `user_id` | PK `(user_id, activity_date)` |
| `user_achievements` | `user_id`, `achievement_id` | PK `(user_id, achievement_id)`, `idx_user_achievements_achievement_id` |
| `contests` | `created_by` | `idx_contests_created_by` |
| `contest_problems` | `contest_id`, `problem_id` | PK `(contest_id, problem_id)`, `idx_contest_problems_problem_id` |
| `contest_registrations` | `contest_id`, `user_id` | PK `(contest_id, user_id)`, `idx_contest_registrations_user_id` |
| `contest_attempts` | `contest_id`, `user_id` | `UNIQUE (contest_id, user_id)`, `idx_contest_attempts_user_id` |
| `contest_results` | `contest_id`, `user_id` | PK `(contest_id, user_id)`, `idx_contest_results_user_id` |
| `rating_history` | `user_id`, `contest_id` | `UNIQUE (user_id, contest_id)`, `idx_rating_history_user_created`, `idx_rating_history_contest_id` |
| `aptitude_categories` | `parent_id` | `idx_aptitude_categories_parent_id` |
| `aptitude_questions` | `category_id` | `idx_aptitude_questions_category_published` |
| `aptitude_options` | `question_id` | `UNIQUE (question_id, label)`, `idx_aptitude_options_question_id` |
| `track_sections` | `track_id` | `UNIQUE (track_id, position)`, `idx_track_sections_track_id` |
| `track_section_questions` | `section_id`, `question_id` | PK `(section_id, question_id)`, `idx_track_section_questions_question_id` |
| `aptitude_attempts` | `user_id`, `track_id`, `category_id` | `idx_aptitude_attempts_user_started`, `idx_aptitude_attempts_track_id`, `idx_aptitude_attempts_category_id` |
| `aptitude_responses` | `attempt_id`, `question_id`, `selected_option_id` | PK `(attempt_id, question_id)`, `idx_aptitude_responses_question_id`, `idx_aptitude_responses_selected_option_id` |

---

## Design Notes & Schema Improvements

1. **Case-Insensitive Uniqueness via Functional Indexes (`users`)**: `users.username` and `users.email` use `varchar` plus explicit functional unique indexes `uq_users_username_lower` (`lower(username)`) and `uq_users_email_lower` (`lower(email)`)—written by hand in Alembic migrations rather than table constraints or the `citext` extension—preserving display casing while avoiding extension-permission issues.
2. **Account Anonymization & Timezone Support (`users`)**: `users.timezone` (`'UTC'` default IANA zone) drives `daily_activity.activity_date` and streak calculations. Account deletion uses soft anonymization (`deleted_at`, `is_active = false`, scrubbing PII/tokens while keeping `username` compliant with `^[A-Za-z0-9_]{3,32}$`) so historical `submissions` and `contest_results` remain intact; hard deletes are admin-only and out of scope.
3. **Reserved Keyword Avoidance (`audit_logs.details`)**: Renamed `audit_logs.metadata` to `audit_logs.details` because SQLAlchemy reserves `.metadata` on Declarative model classes.
4. **Safe Deletion Rules (`SET NULL` / `RESTRICT`) & Contest Submission Integrity**:
   - `audit_logs.actor_user_id`, `problems.created_by`, and `contests.created_by` are nullable with `ON DELETE SET NULL` so removing an account never destroys content or audit history.
   - `submissions.problem_id`, `submissions.language_id`, `point_events.problem_id`, `contest_problems.problem_id`, `aptitude_questions.category_id`, and `aptitude_responses.question_id` use `ON DELETE RESTRICT` so published/referenced content cannot be hard-deleted out from under user history (use `is_published = false` / `is_enabled = false` instead).
   - `submissions (contest_id, problem_id)` references `contest_problems (contest_id, problem_id)` using `MATCH SIMPLE` and `ON DELETE RESTRICT`, allowing `contest_id IS NULL` for practice submissions while rejecting contest submissions for problems not in that contest.
   - `submission_test_results.test_case_id` is nullable with `ON DELETE SET NULL` so test-case maintenance doesn't fail or erase historical submission rows.
   - `aptitude_responses.selected_option_id` is nullable with `ON DELETE SET NULL` so pre-created / skipped question rows can be stored cleanly without dummy option IDs.
5. **Additional Uniqueness, Partial Indexes & Integrity Checks**:
   - Partial unique index `uq_aptitude_options_one_correct` on `aptitude_options (question_id) WHERE is_correct = true` enforces at most one correct option per question ("at least one" is enforced by the service layer).
   - Pre-created `aptitude_responses` rows include `position` (`UNIQUE(attempt_id, position)` and `position > 0`) so each attempt records its exact fixed question set at start time.
   - `submissions` enforces `(status = 'completed' AND verdict IS NOT NULL) OR (status <> 'completed' AND verdict IS NULL)` and `length(source_code) <= 65536`.
   - `aptitude_attempts` enforces `(mode = 'timed' AND deadline_at IS NOT NULL) OR (mode = 'untimed' AND deadline_at IS NULL)`.
   - `contests` enforces `type <> 'scheduled' OR (start_time IS NOT NULL AND end_time IS NOT NULL)`.
   - Added `UNIQUE(problem_id, position)` on `test_cases`, `UNIQUE(contest_id, position)` on `contest_problems`, `UNIQUE(track_id, position)` on `track_sections`, `UNIQUE(question_id, label)` on `aptitude_options`, `UNIQUE(judge0_language_id)` and `UNIQUE(slug)` on `languages`, `UNIQUE(slug)` on `aptitude_categories` and `placement_tracks`, and `CHECK` constraints for all enum-like columns and positive limits.
6. **Row Level Security (RLS) on All Application Tables**: Every application table (all 32 tables) has `ENABLE ROW LEVEL SECURITY` enabled with **no policies** (and **without** `FORCE`). Because Supabase can expose `public`-schema tables through its PostgREST Data API (`anon`/`authenticated` roles), enabling RLS with zero policies denies all external Data API access by default, while the FastAPI backend connects with a privileged database role (`BYPASSRLS`) that is unaffected.
7. **Recomputable Cache (`user_stats`)**: `user_stats` is explicitly treated as a denormalized read cache; an admin/maintenance reconciliation job can recompute every column from `submissions`, `point_events`, `daily_activity`, and `rating_history`.
8. **Postponed Tables**: Per `DEC-016`, `groups` and `group_members` are omitted from the MVP schema and deferred past Phase 12.
