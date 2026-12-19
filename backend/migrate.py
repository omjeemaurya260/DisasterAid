import argparse
from pathlib import Path

from sqlalchemy import create_engine, func, select

from .database import Base, engine as target_engine
from .models import (
    AffectedArea,
    Alert,
    ConsumptionHistory,
    Prediction,
    Resource,
    User,
)


TABLE_ORDER = [
    User.__table__,
    AffectedArea.__table__,
    Resource.__table__,
    ConsumptionHistory.__table__,
    Prediction.__table__,
    Alert.__table__,
]


def migrate_sqlite(source_path: Path):
    if not source_path.is_file():
        raise FileNotFoundError(f"SQLite source database does not exist: {source_path}")

    source_engine = create_engine(f"sqlite:///{source_path.resolve()}")
    try:
        Base.metadata.create_all(bind=target_engine)
        with target_engine.begin() as target:
            row_counts = {
                table.name: target.execute(
                    select(func.count()).select_from(table)
                ).scalar_one()
                for table in TABLE_ORDER
            }
            if any(row_counts.values()):
                raise RuntimeError(
                    "Target database is not empty; migration stopped without "
                    "changing any rows. Back up and review the target before retrying."
                )

            totals = {}
            with source_engine.connect() as source:
                for table in TABLE_ORDER:
                    rows = [dict(row) for row in source.execute(select(table)).mappings()]
                    if rows:
                        target.execute(table.insert(), rows)
                    totals[table.name] = len(rows)
        return totals
    finally:
        source_engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Copy local SQLite data into an empty DATABASE_URL target."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("backend/disaster.db"),
        help="Path to the source SQLite database (default: backend/disaster.db)",
    )
    args = parser.parse_args()
    totals = migrate_sqlite(args.source)
    print("Migration completed; source database was left unchanged.")
    for table, count in totals.items():
        print(f"{table}: {count} rows")


if __name__ == "__main__":
    main()
