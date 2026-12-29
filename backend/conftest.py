import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

os.environ["DATABASE_URL"] = "sqlite://"
from main import app, database


@pytest.fixture
def client(tmp_path):
    url = f"sqlite:///{tmp_path}/test.db"
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env={**os.environ, "DATABASE_URL": url},
        check=True,
    )
    engine = create_engine(url)

    def temp_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[database] = temp_db
    try:
        with TestClient(app, client=(tmp_path.name, 50000)) as c:
            yield c
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
