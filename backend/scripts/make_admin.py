"""CLI script to promote an existing active user to administrator role.

Usage:
    python -m scripts.make_admin <username>
"""

import argparse
import sys

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import create_psycopg_engine
from app.services.admin.service import promote_user_to_admin


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Promote an existing RankUp user to admin.")
    parser.add_argument("username", help="Username of the existing user to promote.")
    args = parser.parse_args(argv)

    settings = get_settings()
    raw_url = settings.get_direct_or_database_url()
    if not raw_url:
        print("Error: Database URL is not configured.", file=sys.stderr)
        return 1

    engine = create_psycopg_engine(raw_url, use_null_pool=True)
    try:
        with Session(engine) as session:
            user = promote_user_to_admin(session, args.username)
        print(f"Promoted user '{user.username}' (id={user.id}) to admin.")
        return 0
    except (LookupError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
