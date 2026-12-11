import pytest

from app import store


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "docket.db"
    store.init_db(path)
    return path
