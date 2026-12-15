"""Idempotent database seed script for RankUp reference data.

Seeds:
- 21 DSA topics
- 3 starter programming languages (disabled until Judge0 IDs are verified)
- Hierarchical aptitude_categories (Quantitative, Logical, Verbal + sub-topics)
- 4 placement_tracks (with empty sections)

Does NOT seed users, problems, or fake statistics.
"""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import create_psycopg_engine
from app.models.aptitude import AptitudeCategory, PlacementTrack
from app.models.problems import Language, Topic

DSA_TOPICS: list[dict[str, str]] = [
    {"name": "Arrays", "slug": "arrays"},
    {"name": "Strings", "slug": "strings"},
    {"name": "Hashing", "slug": "hashing"},
    {"name": "Two Pointers", "slug": "two-pointers"},
    {"name": "Sliding Window", "slug": "sliding-window"},
    {"name": "Binary Search", "slug": "binary-search"},
    {"name": "Sorting", "slug": "sorting"},
    {"name": "Recursion", "slug": "recursion"},
    {"name": "Backtracking", "slug": "backtracking"},
    {"name": "Dynamic Programming", "slug": "dynamic-programming"},
    {"name": "Linked Lists", "slug": "linked-lists"},
    {"name": "Stacks", "slug": "stacks"},
    {"name": "Queues", "slug": "queues"},
    {"name": "Trees", "slug": "trees"},
    {"name": "Binary Search Trees", "slug": "binary-search-trees"},
    {"name": "Graphs", "slug": "graphs"},
    {"name": "Greedy", "slug": "greedy"},
    {"name": "Heaps", "slug": "heaps"},
    {"name": "Bit Manipulation", "slug": "bit-manipulation"},
    {"name": "Tries", "slug": "tries"},
    {"name": "Mathematics", "slug": "mathematics"},
]

# VERIFY against Judge0 /languages before use; kept is_enabled=False until verified.
LANGUAGES: list[dict[str, object]] = [
    {
        "name": "C++ (GCC)",
        "slug": "cpp",
        "judge0_language_id": 54,  # VERIFY against Judge0 /languages before use
        "is_enabled": False,
    },
    {
        "name": "Java",
        "slug": "java",
        "judge0_language_id": 62,  # VERIFY against Judge0 /languages before use
        "is_enabled": False,
    },
    {
        "name": "Python 3",
        "slug": "python",
        "judge0_language_id": 71,  # VERIFY against Judge0 /languages before use
        "is_enabled": False,
    },
]

APTITUDE_TAXONOMY: list[dict[str, object]] = [
    {
        "name": "Quantitative Aptitude",
        "slug": "quantitative-aptitude",
        "children": [
            {"name": "Percentages", "slug": "percentages"},
            {"name": "Profit and Loss", "slug": "profit-and-loss"},
            {"name": "Ratio and Proportion", "slug": "ratio-and-proportion"},
            {"name": "Time and Work", "slug": "time-and-work"},
            {"name": "Time, Speed and Distance", "slug": "time-speed-and-distance"},
            {"name": "Number System", "slug": "number-system"},
            {"name": "Permutation and Combination", "slug": "permutation-and-combination"},
            {"name": "Probability", "slug": "probability"},
            {"name": "Averages and Mixtures", "slug": "averages-and-mixtures"},
            {"name": "Simple and Compound Interest", "slug": "simple-and-compound-interest"},
        ],
    },
    {
        "name": "Logical Reasoning",
        "slug": "logical-reasoning",
        "children": [
            {"name": "Number and Letter Series", "slug": "number-and-letter-series"},
            {"name": "Puzzles", "slug": "puzzles"},
            {"name": "Coding and Decoding", "slug": "coding-and-decoding"},
            {"name": "Blood Relations", "slug": "blood-relations"},
            {"name": "Direction Sense", "slug": "direction-sense"},
            {"name": "Syllogisms", "slug": "syllogisms"},
            {"name": "Seating Arrangement", "slug": "seating-arrangement"},
            {"name": "Data Interpretation", "slug": "data-interpretation"},
        ],
    },
    {
        "name": "Verbal Ability",
        "slug": "verbal-ability",
        "children": [
            {"name": "Reading Comprehension", "slug": "reading-comprehension"},
            {
                "name": "Grammar and Sentence Correction",
                "slug": "grammar-and-sentence-correction",
            },
            {"name": "Synonyms and Antonyms", "slug": "synonyms-and-antonyms"},
            {"name": "Para Jumbles", "slug": "para-jumbles"},
            {"name": "Cloze Test", "slug": "cloze-test"},
        ],
    },
]

PLACEMENT_TRACKS: list[dict[str, str]] = [
    {
        "slug": "tcs-nqt",
        "name": "TCS NQT",
        "description": "Placement preparation track aligned with TCS National Qualifier Test.",
    },
    {
        "slug": "infosys-specialist-programmer",
        "name": "Infosys Specialist Programmer",
        "description": "Advanced algorithmic and problem-solving track for Infosys SP.",
    },
    {
        "slug": "infosys-digital-specialist-engineer",
        "name": "Infosys Digital Specialist Engineer",
        "description": "Coding and aptitude preparation track for Infosys DSE.",
    },
    {
        "slug": "general-placement-prep",
        "name": "General Placement Prep",
        "description": "Foundational DSA and aptitude track for campus placements.",
    },
]


def seed_all(session: Session) -> dict[str, int]:
    """Idempotently upsert reference data into the provided database session."""
    for topic in DSA_TOPICS:
        stmt = (
            pg_insert(Topic)
            .values(name=topic["name"], slug=topic["slug"])
            .on_conflict_do_update(
                index_elements=["slug"],
                set_={"name": topic["name"]},
            )
        )
        session.execute(stmt)

    for lang in LANGUAGES:
        stmt = (
            pg_insert(Language)
            .values(**lang)
            .on_conflict_do_update(
                index_elements=["slug"],
                set_={
                    "name": lang["name"],
                    "judge0_language_id": lang["judge0_language_id"],
                    "is_enabled": lang["is_enabled"],
                },
            )
        )
        session.execute(stmt)

    category_count = 0
    for parent in APTITUDE_TAXONOMY:
        parent_stmt = (
            pg_insert(AptitudeCategory)
            .values(name=parent["name"], slug=parent["slug"], parent_id=None)
            .on_conflict_do_update(
                index_elements=["slug"],
                set_={"name": parent["name"], "parent_id": None},
            )
            .returning(AptitudeCategory.id)
        )
        parent_id = session.execute(parent_stmt).scalar_one()
        category_count += 1

        for child in parent["children"]:  # type: ignore[index]
            child_stmt = (
                pg_insert(AptitudeCategory)
                .values(name=child["name"], slug=child["slug"], parent_id=parent_id)
                .on_conflict_do_update(
                    index_elements=["slug"],
                    set_={"name": child["name"], "parent_id": parent_id},
                )
            )
            session.execute(child_stmt)
            category_count += 1

    for track in PLACEMENT_TRACKS:
        stmt = (
            pg_insert(PlacementTrack)
            .values(**track)
            .on_conflict_do_update(
                index_elements=["slug"],
                set_={
                    "name": track["name"],
                    "description": track["description"],
                },
            )
        )
        session.execute(stmt)

    session.commit()

    return {
        "topics": len(session.execute(select(Topic.id)).all()),
        "languages": len(session.execute(select(Language.id)).all()),
        "aptitude_categories": len(session.execute(select(AptitudeCategory.id)).all()),
        "placement_tracks": len(session.execute(select(PlacementTrack.id)).all()),
    }


def main() -> None:
    settings = get_settings()
    raw_url = settings.get_direct_or_database_url()
    if not raw_url:
        raise RuntimeError(
            "Database URL is not configured. Set DIRECT_DATABASE_URL or DATABASE_URL before seeding."
        )

    engine = create_psycopg_engine(raw_url, use_null_pool=True)
    try:
        with Session(engine) as session:
            counts = seed_all(session)
        print("Seed completed successfully:", counts)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
