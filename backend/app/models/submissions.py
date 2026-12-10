import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import SUBMISSION_STATUSES, SUBMISSION_VERDICTS, sql_in


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["contest_id", "problem_id"],
            ["contest_problems.contest_id", "contest_problems.problem_id"],
            name="fk_submissions_contest_problem",
            match="SIMPLE",
            ondelete="RESTRICT",
        ),
        CheckConstraint(f"status IN {sql_in(SUBMISSION_STATUSES)}", name="status_valid"),
        CheckConstraint(
            f"verdict IS NULL OR verdict IN {sql_in(SUBMISSION_VERDICTS)}",
            name="verdict_valid",
        ),
        CheckConstraint(
            "(status = 'completed' AND verdict IS NOT NULL) OR "
            "(status <> 'completed' AND verdict IS NULL)",
            name="status_verdict_consistency",
        ),
        CheckConstraint("length(source_code) <= 65536", name="source_code_max_len"),
        CheckConstraint("passed_count >= 0", name="passed_count_non_negative"),
        CheckConstraint("total_count >= 0", name="total_count_non_negative"),
        Index("idx_submissions_user_created", "user_id", desc("created_at")),
        Index("idx_submissions_problem_user", "problem_id", "user_id"),
        Index("idx_submissions_contest_user", "contest_id", "user_id"),
        Index("idx_submissions_contest_problem", "contest_id", "problem_id"),
        Index("idx_submissions_language_id", "language_id"),
        Index("idx_submissions_status_created", "status", "created_at"),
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
    language_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("languages.id", ondelete="RESTRICT"), nullable=False
    )
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'pending'")
    )
    verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    passed_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    contest_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contests.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    judged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    test_results: Mapped[list["SubmissionTestResult"]] = relationship(
        back_populates="submission", lazy="raise", passive_deletes=True
    )


class SubmissionTestResult(Base):
    __tablename__ = "submission_test_results"
    __table_args__ = (
        CheckConstraint(f"verdict IN {sql_in(SUBMISSION_VERDICTS)}", name="verdict_valid"),
        Index("idx_submission_test_results_submission_id", "submission_id"),
        Index("idx_submission_test_results_test_case_id", "test_case_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False
    )
    test_case_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("test_cases.id", ondelete="SET NULL"), nullable=True
    )
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)

    submission: Mapped["Submission"] = relationship(back_populates="test_results", lazy="raise")
