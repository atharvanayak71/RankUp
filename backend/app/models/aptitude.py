import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import APTITUDE_MODES, DIFFICULTIES, sql_in


class AptitudeCategory(Base):
    __tablename__ = "aptitude_categories"
    __table_args__ = (Index("idx_aptitude_categories_parent_id", "parent_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("aptitude_categories.id", ondelete="CASCADE"),
        nullable=True,
    )


class AptitudeQuestion(Base):
    __tablename__ = "aptitude_questions"
    __table_args__ = (
        CheckConstraint(f"difficulty IN {sql_in(DIFFICULTIES)}", name="difficulty_valid"),
        Index("idx_aptitude_questions_category_published", "category_id", "is_published"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("aptitude_categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    question_md: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    options: Mapped[list["AptitudeOption"]] = relationship(
        back_populates="question", lazy="raise", passive_deletes=True
    )


class AptitudeOption(Base):
    __tablename__ = "aptitude_options"
    __table_args__ = (
        UniqueConstraint("question_id", "label", name="uq_aptitude_options_question_label"),
        Index(
            "uq_aptitude_options_one_correct",
            "question_id",
            unique=True,
            postgresql_where=text("is_correct = true"),
        ),
        Index("idx_aptitude_options_question_id", "question_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("aptitude_questions.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(8), nullable=False)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))

    question: Mapped["AptitudeQuestion"] = relationship(back_populates="options", lazy="raise")


class PlacementTrack(Base):
    __tablename__ = "placement_tracks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    slug: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))


class TrackSection(Base):
    __tablename__ = "track_sections"
    __table_args__ = (
        UniqueConstraint("track_id", "position", name="uq_track_sections_track_position"),
        CheckConstraint("position > 0", name="position_positive"),
        CheckConstraint("question_count > 0", name="question_count_positive"),
        CheckConstraint("time_limit_minutes > 0", name="time_limit_positive"),
        Index("idx_track_sections_track_id", "track_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    track_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("placement_tracks.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    time_limit_minutes: Mapped[int] = mapped_column(Integer, nullable=False)


class TrackSectionQuestion(Base):
    __tablename__ = "track_section_questions"
    __table_args__ = (Index("idx_track_section_questions_question_id", "question_id"),)

    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("track_sections.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("aptitude_questions.id", ondelete="CASCADE"),
        primary_key=True,
    )


class AptitudeAttempt(Base):
    __tablename__ = "aptitude_attempts"
    __table_args__ = (
        CheckConstraint(f"mode IN {sql_in(APTITUDE_MODES)}", name="mode_valid"),
        CheckConstraint(
            "(mode = 'timed' AND deadline_at IS NOT NULL) OR "
            "(mode = 'untimed' AND deadline_at IS NULL)",
            name="timed_deadline_consistency",
        ),
        Index("idx_aptitude_attempts_user_started", "user_id", desc("started_at")),
        Index("idx_aptitude_attempts_track_id", "track_id"),
        Index("idx_aptitude_attempts_category_id", "category_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    track_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("placement_tracks.id", ondelete="SET NULL"), nullable=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("aptitude_categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accuracy: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)


class AptitudeResponse(Base):
    __tablename__ = "aptitude_responses"
    __table_args__ = (
        UniqueConstraint("attempt_id", "position", name="uq_aptitude_responses_attempt_position"),
        CheckConstraint("position > 0", name="position_positive"),
        CheckConstraint("time_spent_seconds >= 0", name="time_spent_non_negative"),
        Index("idx_aptitude_responses_question_id", "question_id"),
        Index("idx_aptitude_responses_selected_option_id", "selected_option_id"),
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("aptitude_attempts.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("aptitude_questions.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    selected_option_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("aptitude_options.id", ondelete="SET NULL"), nullable=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    time_spent_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
