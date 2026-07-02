import os
import sqlite3
from datetime import date, timedelta

from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "spendly.db")

CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL,
            email         TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id),
            amount      REAL    NOT NULL,
            category    TEXT    NOT NULL,
            date        TEXT    NOT NULL,
            description TEXT,
            created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    conn.close()


def seed_db():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count > 0:
        conn.close()
        return

    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
    )
    user_id = cur.lastrowid

    today = date.today()
    # 8 sample expenses spread across the current month, covering all 7 categories
    # (Food appears twice to reach 8 total); totals 346.24 with Bills as top category
    samples = [
        (user_id,  95.00, "Bills",         (today - timedelta(days=0)).isoformat(),  "Electricity bill"),
        (user_id,  32.50, "Food",          (today - timedelta(days=2)).isoformat(),  "Grocery run"),
        (user_id,  18.00, "Transport",     (today - timedelta(days=4)).isoformat(),  "Metro card recharge"),
        (user_id,  60.00, "Health",        (today - timedelta(days=6)).isoformat(),  "Pharmacy"),
        (user_id,  42.25, "Entertainment", (today - timedelta(days=8)).isoformat(),  "Movie tickets"),
        (user_id,  55.00, "Shopping",      (today - timedelta(days=10)).isoformat(), "New headphones"),
        (user_id,  15.00, "Other",         (today - timedelta(days=12)).isoformat(), "Miscellaneous"),
        (user_id,  28.49, "Food",          (today - timedelta(days=14)).isoformat(), "Restaurant dinner"),
    ]

    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        samples,
    )
    conn.commit()
    conn.close()


def create_user(name, email, password):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, generate_password_hash(password)),
    )
    user_id = cur.lastrowid
    conn.commit()
    conn.close()
    return user_id
