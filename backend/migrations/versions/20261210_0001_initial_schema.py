"""Initial RankUp database schema (32 tables + S1-S10 constraints, indexes, and RLS).

Revision ID: 20261210_0001
Revises:
Create Date: 2026-12-10 22:15:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261210_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ALL_TABLES: tuple[str, ...] = (
    "achievements",
    "aptitude_categories",
    "languages",
    "placement_tracks",
    "topics",
    "users",
    "aptitude_attempts",
    "aptitude_questions",
    "audit_logs",
    "contests",
    "daily_activity",
    "problems",
    "refresh_tokens",
    "track_sections",
    "user_achievements",
    "user_settings",
    "user_stats",
    "aptitude_options",
    "bookmarks",
    "contest_attempts",
    "contest_problems",
    "contest_registrations",
    "contest_results",
    "point_events",
    "problem_templates",
    "problem_topics",
    "rating_history",
    "test_cases",
    "track_section_questions",
    "aptitude_responses",
    "submissions",
    "submission_test_results",
)


def upgrade() -> None:
    # 1. Independent / root tables
    op.create_table(
        "achievements",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "criteria",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_achievements"),
        sa.UniqueConstraint("code", name="uq_achievements_code"),
    )

    op.create_table(
        "aptitude_categories",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["aptitude_categories.id"],
            name="fk_aptitude_categories_parent_id_aptitude_categories",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_aptitude_categories"),
        sa.UniqueConstraint("slug", name="uq_aptitude_categories_slug"),
    )
    op.create_index(
        "idx_aptitude_categories_parent_id",
        "aptitude_categories",
        ["parent_id"],
        unique=False,
    )

    op.create_table(
        "languages",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("slug", sa.String(length=32), nullable=False),
        sa.Column("judge0_language_id", sa.Integer(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_languages"),
        sa.UniqueConstraint("judge0_language_id", name="uq_languages_judge0_language_id"),
        sa.UniqueConstraint("name", name="uq_languages_name"),
        sa.UniqueConstraint("slug", name="uq_languages_slug"),
    )

    op.create_table(
        "placement_tracks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_placement_tracks"),
        sa.UniqueConstraint("slug", name="uq_placement_tracks_slug"),
    )

    op.create_table(
        "topics",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_topics"),
        sa.UniqueConstraint("name", name="uq_topics_name"),
        sa.UniqueConstraint("slug", name="uq_topics_slug"),
    )

    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("username", sa.String(length=32), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=16), server_default=sa.text("'user'"), nullable=False),
        sa.Column("avatar_url", sa.Text(), nullable=True),
        sa.Column(
            "timezone",
            sa.String(length=64),
            server_default=sa.text("'UTC'"),
            nullable=False,
        ),
        sa.Column(
            "is_email_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("username ~ '^[A-Za-z0-9_]{3,32}$'", name="ck_users_username_format"),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_role_valid"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
    )
    # S2: Hand-written expression unique indexes for case-insensitive uniqueness
    op.execute("CREATE UNIQUE INDEX uq_users_username_lower ON users (lower(username))")
    op.execute("CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email))")

    # 2. Second-level tables
    op.create_table(
        "aptitude_attempts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False),
        sa.Column("track_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("accuracy", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.CheckConstraint("mode IN ('timed', 'untimed')", name="ck_aptitude_attempts_mode_valid"),
        sa.CheckConstraint(
            "(mode = 'timed' AND deadline_at IS NOT NULL) OR "
            "(mode = 'untimed' AND deadline_at IS NULL)",
            name="ck_aptitude_attempts_timed_deadline_consistency",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["aptitude_categories.id"],
            name="fk_aptitude_attempts_category_id_aptitude_categories",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["track_id"],
            ["placement_tracks.id"],
            name="fk_aptitude_attempts_track_id_placement_tracks",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_aptitude_attempts_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_aptitude_attempts"),
    )
    op.create_index("idx_aptitude_attempts_category_id", "aptitude_attempts", ["category_id"])
    op.create_index("idx_aptitude_attempts_track_id", "aptitude_attempts", ["track_id"])
    op.create_index(
        "idx_aptitude_attempts_user_started",
        "aptitude_attempts",
        ["user_id", sa.text("started_at DESC")],
    )

    op.create_table(
        "aptitude_questions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("question_md", sa.Text(), nullable=False),
        sa.Column("difficulty", sa.String(length=16), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("source_reference", sa.String(length=255), nullable=True),
        sa.Column("is_published", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')",
            name="ck_aptitude_questions_difficulty_valid",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["aptitude_categories.id"],
            name="fk_aptitude_questions_category_id_aptitude_categories",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_aptitude_questions"),
    )
    op.create_index(
        "idx_aptitude_questions_category_published",
        "aptitude_questions",
        ["category_id", "is_published"],
    )

    op.create_table(
        "audit_logs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "details",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_audit_logs_actor_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_audit_logs"),
    )
    op.create_index(
        "idx_audit_logs_actor_created",
        "audit_logs",
        ["actor_user_id", sa.text("created_at DESC")],
    )
    op.create_index("idx_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])

    op.create_table(
        "contests",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("is_rated", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("type IN ('scheduled', 'anytime')", name="ck_contests_type_valid"),
        sa.CheckConstraint("duration_minutes > 0", name="ck_contests_duration_positive"),
        sa.CheckConstraint(
            "end_time IS NULL OR start_time IS NULL OR end_time > start_time",
            name="ck_contests_window_order",
        ),
        sa.CheckConstraint(
            "type <> 'scheduled' OR (start_time IS NOT NULL AND end_time IS NOT NULL)",
            name="ck_contests_scheduled_window_required",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_contests_created_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_contests"),
        sa.UniqueConstraint("slug", name="uq_contests_slug"),
    )
    op.create_index("idx_contests_created_by", "contests", ["created_by"])
    op.create_index("idx_contests_type_start", "contests", ["type", "start_time"])

    op.create_table(
        "daily_activity",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("activity_date", sa.Date(), nullable=False),
        sa.Column(
            "submissions_count", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column("solved_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_daily_activity_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "activity_date", name="pk_daily_activity"),
    )

    op.create_table(
        "problems",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("statement_md", sa.Text(), nullable=False),
        sa.Column("difficulty", sa.String(length=16), nullable=False),
        sa.Column("input_format", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("output_format", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("constraints", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("time_limit_ms", sa.Integer(), server_default=sa.text("2000"), nullable=False),
        sa.Column(
            "memory_limit_kb", sa.Integer(), server_default=sa.text("262144"), nullable=False
        ),
        sa.Column("is_published", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')", name="ck_problems_difficulty_valid"
        ),
        sa.CheckConstraint("time_limit_ms > 0", name="ck_problems_time_limit_positive"),
        sa.CheckConstraint("memory_limit_kb > 0", name="ck_problems_memory_limit_positive"),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_problems_created_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_problems"),
        sa.UniqueConstraint("slug", name="uq_problems_slug"),
    )
    op.create_index("idx_problems_created_by", "problems", ["created_by"])
    op.create_index(
        "idx_problems_difficulty_published", "problems", ["difficulty", "is_published"]
    )

    op.create_table(
        "refresh_tokens",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["replaced_by_id"],
            ["refresh_tokens.id"],
            name="fk_refresh_tokens_replaced_by_id_refresh_tokens",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_refresh_tokens_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_refresh_tokens"),
        sa.UniqueConstraint("token_hash", name="uq_refresh_tokens_token_hash"),
    )
    op.create_index("idx_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"])
    op.create_index("idx_refresh_tokens_family_id", "refresh_tokens", ["family_id"])
    op.create_index("idx_refresh_tokens_replaced_by_id", "refresh_tokens", ["replaced_by_id"])
    op.create_index("idx_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "track_sections",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("track_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("question_count", sa.Integer(), nullable=False),
        sa.Column("time_limit_minutes", sa.Integer(), nullable=False),
        sa.CheckConstraint("position > 0", name="ck_track_sections_position_positive"),
        sa.CheckConstraint(
            "question_count > 0", name="ck_track_sections_question_count_positive"
        ),
        sa.CheckConstraint(
            "time_limit_minutes > 0", name="ck_track_sections_time_limit_positive"
        ),
        sa.ForeignKeyConstraint(
            ["track_id"],
            ["placement_tracks.id"],
            name="fk_track_sections_track_id_placement_tracks",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_track_sections"),
        sa.UniqueConstraint("track_id", "position", name="uq_track_sections_track_position"),
    )
    op.create_index("idx_track_sections_track_id", "track_sections", ["track_id"])

    op.create_table(
        "user_achievements",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("achievement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "earned_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["achievement_id"],
            ["achievements.id"],
            name="fk_user_achievements_achievement_id_achievements",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_achievements_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "achievement_id", name="pk_user_achievements"),
    )
    op.create_index(
        "idx_user_achievements_achievement_id", "user_achievements", ["achievement_id"]
    )

    op.create_table(
        "user_settings",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "theme", sa.String(length=16), server_default=sa.text("'system'"), nullable=False
        ),
        sa.Column(
            "notification_preferences",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "theme IN ('light', 'dark', 'system')", name="ck_user_settings_theme_valid"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_settings_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name="pk_user_settings"),
    )

    op.create_table(
        "user_stats",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("problems_solved", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("easy_solved", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("medium_solved", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("hard_solved", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("practice_points", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("current_streak", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("longest_streak", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("current_rating", sa.Integer(), server_default=sa.text("1200"), nullable=False),
        sa.Column("last_active_date", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_stats_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name="pk_user_stats"),
    )
    op.create_index(
        "idx_user_stats_current_rating", "user_stats", [sa.text("current_rating DESC")]
    )
    op.create_index(
        "idx_user_stats_practice_points", "user_stats", [sa.text("practice_points DESC")]
    )

    # 3. Third-level tables
    op.create_table(
        "aptitude_options",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.String(length=8), nullable=False),
        sa.Column("option_text", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["aptitude_questions.id"],
            name="fk_aptitude_options_question_id_aptitude_questions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_aptitude_options"),
        sa.UniqueConstraint("question_id", "label", name="uq_aptitude_options_question_label"),
    )
    op.create_index("idx_aptitude_options_question_id", "aptitude_options", ["question_id"])
    # S6: Hand-written partial unique index enforcing at most one correct option per question
    op.execute(
        "CREATE UNIQUE INDEX uq_aptitude_options_one_correct "
        "ON aptitude_options (question_id) WHERE is_correct = true"
    )

    op.create_table(
        "bookmarks",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_bookmarks_problem_id_problems",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_bookmarks_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "problem_id", name="pk_bookmarks"),
    )
    op.create_index("idx_bookmarks_problem_id", "bookmarks", ["problem_id"])

    op.create_table(
        "contest_attempts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("contest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("score", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("penalty_seconds", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.ForeignKeyConstraint(
            ["contest_id"],
            ["contests.id"],
            name="fk_contest_attempts_contest_id_contests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_contest_attempts_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_contest_attempts"),
        sa.UniqueConstraint("contest_id", "user_id", name="uq_contest_attempts_contest_user"),
    )
    op.create_index(
        "idx_contest_attempts_contest_score",
        "contest_attempts",
        ["contest_id", sa.text("score DESC"), "penalty_seconds"],
    )
    op.create_index("idx_contest_attempts_user_id", "contest_attempts", ["user_id"])

    op.create_table(
        "contest_problems",
        sa.Column("contest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("points >= 0", name="ck_contest_problems_points_non_negative"),
        sa.CheckConstraint("position > 0", name="ck_contest_problems_position_positive"),
        sa.ForeignKeyConstraint(
            ["contest_id"],
            ["contests.id"],
            name="fk_contest_problems_contest_id_contests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_contest_problems_problem_id_problems",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("contest_id", "problem_id", name="pk_contest_problems"),
        sa.UniqueConstraint("contest_id", "position", name="uq_contest_problems_contest_position"),
    )
    op.create_index("idx_contest_problems_problem_id", "contest_problems", ["problem_id"])

    op.create_table(
        "contest_registrations",
        sa.Column("contest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "registered_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["contest_id"],
            ["contests.id"],
            name="fk_contest_registrations_contest_id_contests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_contest_registrations_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("contest_id", "user_id", name="pk_contest_registrations"),
    )
    op.create_index("idx_contest_registrations_user_id", "contest_registrations", ["user_id"])

    op.create_table(
        "contest_results",
        sa.Column("contest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("final_rank", sa.Integer(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("penalty_seconds", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["contest_id"],
            ["contests.id"],
            name="fk_contest_results_contest_id_contests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_contest_results_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("contest_id", "user_id", name="pk_contest_results"),
    )
    op.create_index("idx_contest_results_rank", "contest_results", ["contest_id", "final_rank"])
    op.create_index("idx_contest_results_user_id", "contest_results", ["user_id"])

    op.create_table(
        "point_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column(
            "reason",
            sa.String(length=64),
            server_default=sa.text("'first_accepted_solve'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("points >= 0", name="ck_point_events_points_non_negative"),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_point_events_problem_id_problems",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_point_events_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_point_events"),
        sa.UniqueConstraint("user_id", "problem_id", name="uq_point_events_user_problem"),
    )
    op.create_index("idx_point_events_problem_id", "point_events", ["problem_id"])
    op.create_index(
        "idx_point_events_user_created",
        "point_events",
        ["user_id", sa.text("created_at DESC")],
    )

    op.create_table(
        "problem_templates",
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("language_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("starter_code", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.ForeignKeyConstraint(
            ["language_id"],
            ["languages.id"],
            name="fk_problem_templates_language_id_languages",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_problem_templates_problem_id_problems",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("problem_id", "language_id", name="pk_problem_templates"),
    )
    op.create_index(
        "idx_problem_templates_language_id", "problem_templates", ["language_id"]
    )

    op.create_table(
        "problem_topics",
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_problem_topics_problem_id_problems",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name="fk_problem_topics_topic_id_topics",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("problem_id", "topic_id", name="pk_problem_topics"),
    )
    op.create_index("idx_problem_topics_topic_id", "problem_topics", ["topic_id"])

    op.create_table(
        "rating_history",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("contest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("old_rating", sa.Integer(), nullable=False),
        sa.Column("new_rating", sa.Integer(), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("final_rank", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["contest_id"],
            ["contests.id"],
            name="fk_rating_history_contest_id_contests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_rating_history_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_rating_history"),
        sa.UniqueConstraint("user_id", "contest_id", name="uq_rating_history_user_contest"),
    )
    op.create_index("idx_rating_history_contest_id", "rating_history", ["contest_id"])
    op.create_index(
        "idx_rating_history_user_created", "rating_history", ["user_id", "created_at"]
    )

    op.create_table(
        "test_cases",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("input", sa.Text(), nullable=False),
        sa.Column("expected_output", sa.Text(), nullable=False),
        sa.Column("is_sample", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("position > 0", name="ck_test_cases_position_positive"),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_test_cases_problem_id_problems",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_test_cases"),
        sa.UniqueConstraint("problem_id", "position", name="uq_test_cases_problem_position"),
    )
    op.create_index(
        "idx_test_cases_problem_sample", "test_cases", ["problem_id", "is_sample", "position"]
    )

    op.create_table(
        "track_section_questions",
        sa.Column("section_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["aptitude_questions.id"],
            name="fk_track_section_questions_question_id_aptitude_questions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["section_id"],
            ["track_sections.id"],
            name="fk_track_section_questions_section_id_track_sections",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("section_id", "question_id", name="pk_track_section_questions"),
    )
    op.create_index(
        "idx_track_section_questions_question_id", "track_section_questions", ["question_id"]
    )

    # 4. Fourth-level tables
    op.create_table(
        "aptitude_responses",
        sa.Column("attempt_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("selected_option_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=True),
        sa.Column(
            "time_spent_seconds", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.CheckConstraint("position > 0", name="ck_aptitude_responses_position_positive"),
        sa.CheckConstraint(
            "time_spent_seconds >= 0", name="ck_aptitude_responses_time_spent_non_negative"
        ),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["aptitude_attempts.id"],
            name="fk_aptitude_responses_attempt_id_aptitude_attempts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["aptitude_questions.id"],
            name="fk_aptitude_responses_question_id_aptitude_questions",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["selected_option_id"],
            ["aptitude_options.id"],
            name="fk_aptitude_responses_selected_option_id_aptitude_options",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("attempt_id", "question_id", name="pk_aptitude_responses"),
        sa.UniqueConstraint("attempt_id", "position", name="uq_aptitude_responses_attempt_position"),
    )
    op.create_index("idx_aptitude_responses_question_id", "aptitude_responses", ["question_id"])
    op.create_index(
        "idx_aptitude_responses_selected_option_id",
        "aptitude_responses",
        ["selected_option_id"],
    )

    op.create_table(
        "submissions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("problem_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("language_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column(
            "status", sa.String(length=20), server_default=sa.text("'pending'"), nullable=False
        ),
        sa.Column("verdict", sa.String(length=32), nullable=True),
        sa.Column("time_ms", sa.Integer(), nullable=True),
        sa.Column("memory_kb", sa.Integer(), nullable=True),
        sa.Column("passed_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("total_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("contest_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("judged_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'system_error')",
            name="ck_submissions_status_valid",
        ),
        sa.CheckConstraint(
            "verdict IS NULL OR verdict IN ('accepted', 'wrong_answer', "
            "'time_limit_exceeded', 'memory_limit_exceeded', 'runtime_error', 'compilation_error')",
            name="ck_submissions_verdict_valid",
        ),
        sa.CheckConstraint(
            "(status = 'completed' AND verdict IS NOT NULL) OR "
            "(status <> 'completed' AND verdict IS NULL)",
            name="ck_submissions_status_verdict_consistency",
        ),
        sa.CheckConstraint("length(source_code) <= 65536", name="ck_submissions_source_code_max_len"),
        sa.CheckConstraint("passed_count >= 0", name="ck_submissions_passed_count_non_negative"),
        sa.CheckConstraint("total_count >= 0", name="ck_submissions_total_count_non_negative"),
        sa.ForeignKeyConstraint(
            ["contest_id"],
            ["contests.id"],
            name="fk_submissions_contest_id_contests",
            ondelete="SET NULL",
        ),
        # S5: Hand-written composite FK (MATCH SIMPLE allows NULL contest_id)
        sa.ForeignKeyConstraint(
            ["contest_id", "problem_id"],
            ["contest_problems.contest_id", "contest_problems.problem_id"],
            name="fk_submissions_contest_problem",
            match="SIMPLE",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["language_id"],
            ["languages.id"],
            name="fk_submissions_language_id_languages",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_submissions_problem_id_problems",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_submissions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_submissions"),
    )
    op.create_index("idx_submissions_contest_problem", "submissions", ["contest_id", "problem_id"])
    op.create_index("idx_submissions_contest_user", "submissions", ["contest_id", "user_id"])
    op.create_index("idx_submissions_language_id", "submissions", ["language_id"])
    op.create_index("idx_submissions_problem_user", "submissions", ["problem_id", "user_id"])
    op.create_index("idx_submissions_status_created", "submissions", ["status", "created_at"])
    op.create_index(
        "idx_submissions_user_created",
        "submissions",
        ["user_id", sa.text("created_at DESC")],
    )

    # 5. Fifth-level table
    op.create_table(
        "submission_test_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("test_case_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("verdict", sa.String(length=32), nullable=False),
        sa.Column("time_ms", sa.Integer(), nullable=True),
        sa.Column("memory_kb", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "verdict IN ('accepted', 'wrong_answer', 'time_limit_exceeded', "
            "'memory_limit_exceeded', 'runtime_error', 'compilation_error')",
            name="ck_submission_test_results_verdict_valid",
        ),
        sa.ForeignKeyConstraint(
            ["submission_id"],
            ["submissions.id"],
            name="fk_submission_test_results_submission_id_submissions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["test_case_id"],
            ["test_cases.id"],
            name="fk_submission_test_results_test_case_id_test_cases",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_submission_test_results"),
    )
    op.create_index(
        "idx_submission_test_results_submission_id",
        "submission_test_results",
        ["submission_id"],
    )
    op.create_index(
        "idx_submission_test_results_test_case_id",
        "submission_test_results",
        ["test_case_id"],
    )

    # S10: Enable Row Level Security (no policies, no FORCE) on every application table
    for table_name in ALL_TABLES:
        op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table_name in reversed(ALL_TABLES):
        op.drop_table(table_name)
