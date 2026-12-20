import pytest

from scripts.seed_database import seed_database


@pytest.fixture
def sample_db(tmp_path):
    """Create an isolated database for each test."""

    db_path = tmp_path / "test_retail.db"

    seed_database(db_path)

    return db_path