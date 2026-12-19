import pytest
from sqlalchemy import create_engine, select

from backend import migrate
from backend.database import Base, normalize_database_url
from backend.models import AffectedArea, Resource, User


def test_normalizes_managed_postgres_urls():
    assert normalize_database_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalize_database_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalize_database_url("sqlite:///local.db") == "sqlite:///local.db"


def test_migration_copies_rows_and_refuses_nonempty_target(tmp_path, monkeypatch):
    source_path = tmp_path / "source.db"
    target_path = tmp_path / "target.db"
    source = create_engine(f"sqlite:///{source_path}")
    target = create_engine(f"sqlite:///{target_path}")
    Base.metadata.create_all(source)
    with source.begin() as connection:
        connection.execute(User.__table__.insert(), {"username": "preserved-user"})
        connection.execute(
            AffectedArea.__table__.insert(),
            {
                "name": "Preserved Area",
                "disaster_type": "Flood",
                "affected_population": 100,
                "severity_level": "Moderate",
            },
        )
    monkeypatch.setattr(migrate, "target_engine", target)

    assert migrate.migrate_sqlite(source_path) == {
        "users": 1,
        "affected_areas": 1,
        "resources": 0,
        "consumption_history": 0,
        "predictions": 0,
        "alerts": 0,
    }
    with target.begin() as connection:
        area_id = connection.execute(
            select(AffectedArea.__table__.c.id)
        ).scalar_one()
        connection.execute(
            Resource.__table__.insert(),
            {
                "name": "Keep this row",
                "category": "Food",
                "area_id": area_id,
                "available_quantity": 20,
                "unit": "kg",
                "daily_consumption": 2,
            },
        )

    with pytest.raises(RuntimeError, match="Target database is not empty"):
        migrate.migrate_sqlite(source_path)
    with target.connect() as connection:
        assert connection.execute(
            select(Resource.__table__.c.name)
        ).scalar_one() == "Keep this row"

    source.dispose()
    target.dispose()
