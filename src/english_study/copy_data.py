"""Copy decks and cards from the SQLite file into the database at DATABASE_URL.

uv run --env-file .env python -m english_study.copy_data
"""

import os
import sys

from sqlalchemy import Engine, create_engine, func, insert, select

from .config import database_path
from .models import Card, Deck, db

TABLES = [Deck.__table__, Card.__table__]  # parents first: card.deck_id points to deck


def copy_data(source: Engine, target: Engine) -> dict[str, int]:
    """Copy every row, keeping ids. Returns the number of rows copied per table."""
    db.metadata.create_all(target)
    counts = {}
    # One transaction: if any row fails, the target stays empty.
    with source.connect() as src, target.begin() as dst:
        for table in TABLES:
            if dst.scalar(select(func.count()).select_from(table)):
                raise ValueError(f"Bảng {table.name} ở database đích đã có dữ liệu.")
        for table in TABLES:
            rows = [dict(row) for row in src.execute(select(table)).mappings()]
            if rows:
                dst.execute(insert(table), rows)
            counts[table.name] = len(rows)
    return counts


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Chưa đặt DATABASE_URL (database đích).")
    path = database_path()
    if not path.exists():
        sys.exit(f"Không tìm thấy file SQLite: {path}")
    try:
        counts = copy_data(create_engine(f"sqlite:///{path.as_posix()}"), create_engine(url))
    except ValueError as error:
        sys.exit(str(error))
    print(f"Đã chép {counts['deck']} bộ thẻ, {counts['card']} thẻ.")


if __name__ == "__main__":
    main()
