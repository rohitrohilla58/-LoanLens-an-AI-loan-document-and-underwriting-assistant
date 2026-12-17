import pytest
from backend.app.db import initialize_database

@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv("LOANLENS_DB_PATH", str(tmp_path / "loanlens-test.sqlite3"))
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    initialize_database()
    yield
