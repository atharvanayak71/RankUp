"""Real PostgreSQL schema, migration, RLS, seed, and constraint tests.

Runs ONLY against TEST_DATABASE_URL (skipped if unset).
Refuses to run if TEST_DATABASE_URL matches DATABASE_URL or DIRECT_DATABASE_URL.
"""

from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import create_psycopg_engine, normalize_psycopg_url
from app.models import (
    AptitudeCategory,
    AptitudeOption,
    AptitudeQuestion,
    Base,
    Contest,
    ContestProblem,
    Language,
    PointEvent,
    Problem,
    Submission,
    SubmissionTestResult,
    TestCase as ProblemTestCase,
    User,
)
from scripts.seed import seed_all

BACKEND_DIR = Path(__file__).resolve().parents[1]


class MaskedDatabaseUrl:
    """Wrapper around a database URL whose str/repr never reveals credentials."""

    __slots__ = ("_url",)

    def __init__(self, url: str) -> None:
        self._url = url

    def get_secret_value(self) -> str:
        return self._url

    def __repr__(self) -> str:
        return "MaskedDatabaseUrl(***)"

    def __str__(self) -> str:
        return "***"


def _get_isolated_test_db_url() -> MaskedDatabaseUrl:
    get_settings.cache_clear()
    settings = get_settings()
    if settings.TEST_DATABASE_URL is None or not settings.get_test_database_url():
        pytest.skip("TEST_DATABASE_URL is not configured; skipping real DB tests.")

    masked_test = MaskedDatabaseUrl(settings.get_test_database_url() or "")
    for forbidden_name, forbidden_url in (
        ("DATABASE_URL", settings.get_database_url()),
        ("DIRECT_DATABASE_URL", settings.get_direct_or_database_url()),
    ):
        if forbidden_url and normalize_psycopg_url(forbidden_url) == normalize_psycopg_url(
            masked_test.get_secret_value()
        ):
            raise RuntimeError(
                f"SAFETY ABORT: TEST_DATABASE_URL is identical to {forbidden_name}. "
                "DB tests must use a separate isolated database."
            )
    return masked_test


def _alembic_config(db_url: MaskedDatabaseUrl) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", normalize_psycopg_url(db_url.get_secret_value()))
    return cfg


@pytest.fixture(scope="module")
def test_db_url() -> MaskedDatabaseUrl:
    return _get_isolated_test_db_url()


@pytest.fixture(scope="module")
def db_engine(test_db_url: MaskedDatabaseUrl) -> Generator[Engine, None, None]:
    cfg = _alembic_config(test_db_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    engine = create_psycopg_engine(test_db_url.get_secret_value(), use_null_pool=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    with Session(db_engine) as session:
        yield session
        session.rollback()


def test_db_tests_refuse_identical_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/rankup")
    monkeypatch.setenv("TEST_DATABASE_URL", "postgres://user:pass@localhost:5432/rankup")
    with pytest.raises(RuntimeError, match="SAFETY ABORT"):
        _get_isolated_test_db_url()


def test_migration_upgrade_downgrade_upgrade_and_alembic_check(
    test_db_url: MaskedDatabaseUrl,
) -> None:
    cfg = _alembic_config(test_db_url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.check(cfg)


def test_all_tables_exist_and_have_rls_enabled(db_engine: Engine) -> None:
    expected_tables = set(Base.metadata.tables.keys())
    assert len(expected_tables) == 32

    with db_engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind = 'r'
                """
            )
        ).all()

    rls_by_table = {row[0]: (row[1], row[2]) for row in rows}
    for table_name in expected_tables:
        assert table_name in rls_by_table, f"Missing table: {table_name}"
        rls_enabled, rls_forced = rls_by_table[table_name]
        assert rls_enabled is True, f"RLS not enabled on {table_name}"
        assert rls_forced is False, f"RLS should not be FORCEd on {table_name}"


def test_username_and_email_case_insensitive_uniqueness_and_check(db_session: Session) -> None:
    db_session.add(
        User(
            username="Alice_Dev",
            email="Alice@Example.com",
            password_hash="argon2-placeholder-hash",
        )
    )
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                User(
                    username="alice_dev",
                    email="other@example.com",
                    password_hash="argon2-placeholder-hash",
                )
            )
            db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                User(
                    username="Bob_Dev",
                    email="alice@example.com",
                    password_hash="argon2-placeholder-hash",
                )
            )
            db_session.flush()

    # Over-length username (>32 chars) triggers varchar(32) DataError before CHECK
    with pytest.raises(DataError):
        with db_session.begin_nested():
            db_session.add(
                User(
                    username="a" * 33,
                    email=f"{uuid4().hex}@example.com",
                    password_hash="argon2-placeholder-hash",
                )
            )
            db_session.flush()

    # CHECK (^[A-Za-z0-9_]{3,32}$) rejects <3 chars, spaces, and symbols
    for bad_username in ("ab", "bad name", "bad-name!"):
        with pytest.raises(IntegrityError):
            with db_session.begin_nested():
                db_session.add(
                    User(
                        username=bad_username,
                        email=f"{uuid4().hex}@example.com",
                        password_hash="argon2-placeholder-hash",
                    )
                )
                db_session.flush()


def test_point_events_unique_award_per_user_problem(db_session: Session) -> None:
    user = User(
        username=f"u_{uuid4().hex[:10]}",
        email=f"{uuid4().hex}@example.com",
        password_hash="argon2-placeholder-hash",
    )
    problem = Problem(
        slug=f"prob-{uuid4().hex[:8]}",
        title="Test Problem",
        statement_md="Solve it.",
        difficulty="easy",
    )
    db_session.add_all([user, problem])
    db_session.flush()

    db_session.add(PointEvent(user_id=user.id, problem_id=problem.id, points=10))
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(PointEvent(user_id=user.id, problem_id=problem.id, points=10))
            db_session.flush()


def test_submissions_checks_composite_fk_restrict_and_test_case_set_null(
    db_session: Session,
) -> None:
    user = User(
        username=f"sub_{uuid4().hex[:10]}",
        email=f"{uuid4().hex}@example.com",
        password_hash="argon2-placeholder-hash",
    )
    problem_in = Problem(
        slug=f"in-{uuid4().hex[:8]}",
        title="In Contest",
        statement_md="Solve.",
        difficulty="medium",
    )
    problem_out = Problem(
        slug=f"out-{uuid4().hex[:8]}",
        title="Outside Contest",
        statement_md="Solve.",
        difficulty="easy",
    )
    lang = Language(
        name=f"Lang-{uuid4().hex[:6]}",
        slug=f"lang-{uuid4().hex[:6]}",
        judge0_language_id=int(uuid4().int % 100000) + 1000,
    )
    contest = Contest(
        title="Weekly",
        slug=f"contest-{uuid4().hex[:8]}",
        type="anytime",
        duration_minutes=60,
    )
    db_session.add_all([user, problem_in, problem_out, lang, contest])
    db_session.flush()

    db_session.add(
        ContestProblem(contest_id=contest.id, problem_id=problem_in.id, points=100, position=1)
    )
    tc = ProblemTestCase(
        problem_id=problem_in.id,
        input="1 2",
        expected_output="3",
        is_sample=False,
        position=1,
    )
    db_session.add(tc)
    db_session.flush()

    # Invalid status/verdict combos and oversized source_code
    for bad_status, bad_verdict, bad_code in (
        ("pending", "accepted", "print(3)"),
        ("completed", None, "print(3)"),
        ("pending", None, "x" * 65537),
    ):
        with pytest.raises(IntegrityError):
            with db_session.begin_nested():
                db_session.add(
                    Submission(
                        user_id=user.id,
                        problem_id=problem_in.id,
                        language_id=lang.id,
                        source_code=bad_code,
                        status=bad_status,
                        verdict=bad_verdict,
                    )
                )
                db_session.flush()

    # Contest submission referencing problem NOT in contest_problems -> rejected by composite FK
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                Submission(
                    user_id=user.id,
                    problem_id=problem_out.id,
                    language_id=lang.id,
                    source_code="print(1)",
                    status="pending",
                    verdict=None,
                    contest_id=contest.id,
                )
            )
            db_session.flush()

    # Valid practice submission (contest_id=None) + test result
    sub = Submission(
        user_id=user.id,
        problem_id=problem_in.id,
        language_id=lang.id,
        source_code="print(3)",
        status="completed",
        verdict="accepted",
        contest_id=None,
    )
    db_session.add(sub)
    db_session.flush()

    res = SubmissionTestResult(
        submission_id=sub.id,
        test_case_id=tc.id,
        verdict="accepted",
        time_ms=10,
        memory_kb=1024,
    )
    db_session.add(res)
    db_session.flush()

    # Deleting test_case sets submission_test_results.test_case_id to NULL
    db_session.delete(tc)
    db_session.flush()
    db_session.refresh(res)
    assert res.test_case_id is None

    # Deleting problem referenced by submission is RESTRICTed
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(problem_in)
            db_session.flush()


def test_aptitude_options_partial_unique_correct_option(db_session: Session) -> None:
    cat = AptitudeCategory(name="Quant", slug=f"quant-{uuid4().hex[:8]}")
    db_session.add(cat)
    db_session.flush()

    q = AptitudeQuestion(category_id=cat.id, question_md="2+2?", difficulty="easy")
    db_session.add(q)
    db_session.flush()

    db_session.add_all(
        [
            AptitudeOption(question_id=q.id, label="A", option_text="3", is_correct=False),
            AptitudeOption(question_id=q.id, label="B", option_text="4", is_correct=True),
            AptitudeOption(question_id=q.id, label="C", option_text="5", is_correct=False),
        ]
    )
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                AptitudeOption(question_id=q.id, label="D", option_text="6", is_correct=True)
            )
            db_session.flush()


def test_seed_is_idempotent(db_engine: Engine) -> None:
    with Session(db_engine) as session:
        first_counts = seed_all(session)
        second_counts = seed_all(session)

    assert first_counts == second_counts
    assert first_counts["topics"] == 21
    assert first_counts["languages"] == 3
    assert first_counts["placement_tracks"] == 4
    assert first_counts["aptitude_categories"] == 26
