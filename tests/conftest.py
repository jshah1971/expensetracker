import os

import pytest
from werkzeug.security import generate_password_hash

import database.db as db_module
from app import app as flask_app
from database.db import get_db, init_db, seed_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db_path = tmp_path / "test_spendly.db"
    monkeypatch.setattr(db_module, "DB_PATH", str(test_db_path))

    init_db()
    seed_db()

    flask_app.config["TESTING"] = True
    with flask_app.test_client() as test_client:
        yield test_client


@pytest.fixture
def new_user_id(client):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Fresh User", "fresh@spendly.com", generate_password_hash("freshpass")),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id


@pytest.fixture
def seed_user_id(client):
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("demo@spendly.com",)
    ).fetchone()
    conn.close()
    return row["id"]
