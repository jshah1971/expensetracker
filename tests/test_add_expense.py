"""
Tests for GET and POST /expenses/add (Step 7 — Add Expense)

Spec:
  - GET /expenses/add is protected: unauthenticated requests redirect to /login (302)
  - GET /expenses/add authenticated: returns 200, all 7 category options present, form uses POST
  - POST /expenses/add is protected: unauthenticated requests redirect to /login (302)
  - POST with valid data inserts a row in `expenses` and redirects to /profile (302)
  - POST with missing amount, amount=0, or non-numeric amount returns 200 with error
  - POST with an invalid category returns 200 with error
  - POST with an invalid date string returns 200 with error
  - POST with no description inserts a NULL description and redirects to /profile (302)
"""

from urllib.parse import urlparse

import pytest
from werkzeug.security import generate_password_hash

from database.db import get_db

CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]


# ---------------------------------------------------------------------------
# Local fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def test_user(client):
    """Creates an isolated test user and returns their id. No dependency on seed data."""
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Add Test User", "adduser@example.com", generate_password_hash("addpass")),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id


@pytest.fixture
def auth_client(client, test_user):
    """Returns a test client with test_user's session injected."""
    with client.session_transaction() as sess:
        sess["user_id"] = test_user
    return client


# ---------------------------------------------------------------------------
# GET /expenses/add
# ---------------------------------------------------------------------------

class TestAddExpenseGet:
    def test_unauthenticated_get_redirects_to_login(self, client):
        """GET /expenses/add without a session must redirect to /login (302)."""
        response = client.get("/expenses/add")
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/login"

    def test_authenticated_get_returns_200(self, auth_client):
        """GET /expenses/add for a logged-in user must return 200."""
        response = auth_client.get("/expenses/add")
        assert response.status_code == 200

    def test_authenticated_get_renders_all_categories(self, auth_client):
        """The add expense form must list all 7 valid category options."""
        response = auth_client.get("/expenses/add")
        body = response.data.decode()
        for category in CATEGORIES:
            assert category in body, f"Category '{category}' missing from add expense form"

    def test_authenticated_get_form_uses_post_method(self, auth_client):
        """The add expense form must declare method='POST' so submissions reach POST /expenses/add."""
        response = auth_client.get("/expenses/add")
        body = response.data.decode().lower()
        assert 'method="post"' in body


# ---------------------------------------------------------------------------
# POST /expenses/add — auth guard
# ---------------------------------------------------------------------------

class TestAddExpensePostAuth:
    def test_unauthenticated_post_redirects_to_login(self, client):
        """POST /expenses/add without a session must redirect to /login (302)."""
        response = client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Lunch",
        })
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/login"


# ---------------------------------------------------------------------------
# POST /expenses/add — happy path
# ---------------------------------------------------------------------------

class TestAddExpensePostSuccess:
    def test_valid_post_redirects_to_profile(self, auth_client):
        """A valid expense submission must redirect to /profile (302)."""
        response = auth_client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Lunch",
        })
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/profile"

    def test_valid_post_inserts_expense_row(self, auth_client, test_user):
        """A valid expense submission must create a row in expenses with the submitted values."""
        auth_client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Lunch",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT amount, category, date, description FROM expenses "
            "WHERE user_id = ? AND category = ? AND date = ?",
            (test_user, "Food", "2026-03-20"),
        ).fetchone()
        conn.close()

        assert row is not None, "Expected an expense row after successful submission"
        assert row["amount"] == 50.0
        assert row["description"] == "Lunch"

    def test_no_description_inserts_null_and_redirects(self, auth_client, test_user):
        """Omitting description must store NULL in DB and still redirect to /profile (302)."""
        response = auth_client.post("/expenses/add", data={
            "amount": "25.0",
            "category": "Transport",
            "date": "2026-03-21",
            "description": "",
        })
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/profile"

        conn = get_db()
        row = conn.execute(
            "SELECT description FROM expenses WHERE user_id = ? AND date = ?",
            (test_user, "2026-03-21"),
        ).fetchone()
        conn.close()

        assert row is not None
        assert row["description"] is None


# ---------------------------------------------------------------------------
# POST /expenses/add — validation failures
# ---------------------------------------------------------------------------

class TestAddExpensePostValidation:
    def test_missing_amount_returns_200_with_error(self, auth_client):
        """Submitting with no amount must return 200 with an error message."""
        response = auth_client.post("/expenses/add", data={
            "amount": "",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_zero_amount_returns_200_with_error(self, auth_client):
        """amount=0 is not a valid expense amount and must return 200 with an error."""
        response = auth_client.post("/expenses/add", data={
            "amount": "0",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_negative_amount_returns_200_with_error(self, auth_client):
        """A negative amount must return 200 with an error — amounts must be positive."""
        response = auth_client.post("/expenses/add", data={
            "amount": "-10",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_non_numeric_amount_returns_200_with_error(self, auth_client):
        """A non-numeric amount string must return 200 with an error."""
        response = auth_client.post("/expenses/add", data={
            "amount": "abc",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_invalid_category_returns_200_with_error(self, auth_client):
        """A category not in the allowed list must return 200 with an error."""
        response = auth_client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "Vacation",  # not in CATEGORIES
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "valid category" in response.data.decode()

    def test_empty_category_returns_200_with_error(self, auth_client):
        """Submitting with no category selected must return 200 with an error."""
        response = auth_client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "valid category" in response.data.decode()

    def test_invalid_date_string_returns_200_with_error(self, auth_client):
        """A date that does not match YYYY-MM-DD must return 200 with an error."""
        response = auth_client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "Food",
            "date": "not-a-date",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "valid date" in response.data.decode()

    def test_empty_date_returns_200_with_error(self, auth_client):
        """Submitting with no date must return 200 with an error."""
        response = auth_client.post("/expenses/add", data={
            "amount": "50.0",
            "category": "Food",
            "date": "",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "valid date" in response.data.decode()

    def test_validation_error_does_not_insert_row(self, auth_client, test_user):
        """When validation fails, no expense row must be written to the database."""
        conn = get_db()
        count_before = conn.execute(
            "SELECT COUNT(*) FROM expenses WHERE user_id = ?", (test_user,)
        ).fetchone()[0]
        conn.close()

        auth_client.post("/expenses/add", data={
            "amount": "0",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Should not be saved",
        })

        conn = get_db()
        count_after = conn.execute(
            "SELECT COUNT(*) FROM expenses WHERE user_id = ?", (test_user,)
        ).fetchone()[0]
        conn.close()

        assert count_after == count_before
