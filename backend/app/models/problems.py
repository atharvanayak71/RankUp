import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import DIFFICULTIES, sql_in


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)


class Problem(Base):
    __tablename__ = "problems"
    __table_args__ = (
        CheckConstraint(f"difficulty IN {sql_in(DIFFICULTIES)}", name="difficulty_valid"),
        CheckConstraint("time_limit_ms > 0", name="time_limit_positive"),
        CheckConstraint("memory_limit_kb > 0", name="memory_limit_positive"),
        Index("idx_problems_difficulty_published", "difficulty", "is_published"),
        Index("idx_problems_created_by", "created_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    slug: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    statement_md: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    input_format: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    output_format: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    constraints: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_limit_ms: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("2000")
    )
    memory_limit_kb: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("262144")
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    test_cases: Mapped[list["TestCase"]] = relationship(
        back_populates="problem", lazy="raise", passive_deletes=True
    )
    templates: Mapped[list["ProblemTemplate"]] = relationship(
        back_populates="problem", lazy="raise", passive_deletes=True
    )


class ProblemTopic(Base):
    __tablename__ = "problem_topics"
    __table_args__ = (Index("idx_problem_topics_topic_id", "topic_id"),)

    problem_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("problems.id", ondelete="CASCADE"), primary_key=True
    )
    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )


class TestCase(Base):
    __tablename__ = "test_cases"
    __table_args__ = (
        UniqueConstraint("problem_id", "position", name="uq_test_cases_problem_position"),
        CheckConstraint("position > 0", name="position_positive"),
        Index("idx_test_cases_problem_sample", "problem_id", "is_sample", "position"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False
    )
    input: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    problem: Mapped["Problem"] = relationship(back_populates="test_cases", lazy="raise")


class Language(Base):
    __tablename__ = "languages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    judge0_language_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class ProblemTemplate(Base):
    __tablename__ = "problem_templates"
    __table_args__ = (Index("idx_problem_templates_language_id", "language_id"),)

    problem_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("problems.id", ondelete="CASCADE"), primary_key=True
    )
    language_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("languages.id", ondelete="CASCADE"), primary_key=True
    )
    starter_code: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))

    problem: Mapped["Problem"] = relationship(back_populates="templates", lazy="raise")
    language: Mapped["Language"] = relationship(lazy="raise")


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (Index("idx_bookmarks_problem_id", "problem_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("problems.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
