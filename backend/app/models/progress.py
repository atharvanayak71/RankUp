import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PointEvent(Base):
    __tablename__ = "point_events"
    __table_args__ = (
        UniqueConstraint("user_id", "problem_id", name="uq_point_events_user_problem"),
        CheckConstraint("points >= 0", name="points_non_negative"),
        Index("idx_point_events_problem_id", "problem_id"),
        Index("idx_point_events_user_created", "user_id", desc("created_at")),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("problems.id", ondelete="RESTRICT"), nullable=False
    )
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'first_accepted_solve'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class UserStat(Base):
    __tablename__ = "user_stats"
    __table_args__ = (
        Index("idx_user_stats_practice_points", desc("practice_points")),
        Index("idx_user_stats_current_rating", desc("current_rating")),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    problems_solved: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    easy_solved: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    medium_solved: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    hard_solved: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    practice_points: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    longest_streak: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    current_rating: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1200")
    )
    last_active_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    user: Mapped["User"] = relationship(back_populates="stats", lazy="raise")  # type: ignore[name-defined]


class DailyActivity(Base):
    __tablename__ = "daily_activity"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    activity_date: Mapped[date] = mapped_column(Date, primary_key=True)
    submissions_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    solved_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))


class Achievement(Base):
    __tablename__ = "achievements"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    criteria: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )


class UserAchievement(Base):
    __tablename__ = "user_achievements"
    __table_args__ = (Index("idx_user_achievements_achievement_id", "achievement_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    achievement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("achievements.id", ondelete="CASCADE"), primary_key=True
    )
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
