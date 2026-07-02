"""
Tests for GET and POST /expenses/<id>/edit (Step 8 — Edit Expense)

Spec:
  - GET is protected: unauthenticated requests redirect to /login (302)
  - GET authenticated, own expense: returns 200; form pre-filled with current values;
    the expense's category is the selected option in the category dropdown
  - GET authenticated, other user's expense: 404
  - GET authenticated, non-existent id: 404
  - POST authenticated, valid data: updates row in DB and redirects to /profile (302)
  - POST authenticated, other user's expense: 404 (no update performed)
  - POST with missing/zero/negative/non-numeric amount: 200 with error
  - POST with invalid category: 200 with error
  - POST with invalid date: 200 with error
  - POST with no description: stores NULL in DB and redirects to /profile (302)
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
    """Creates an isolated test user; returns their id."""
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Edit Test User", "edituser@example.com", generate_password_hash("editpass")),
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


@pytest.fixture
def test_expense(client, test_user):
    """Creates one expense owned by test_user; returns the expense id."""
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        (test_user, 25.00, "Food", "2026-03-20", "Original description"),
    )
    conn.commit()
    expense_id = cur.lastrowid
    conn.close()
    return expense_id


@pytest.fixture
def other_user_expense(client):
    """Creates a second user with one expense; returns that expense's id.

    Used to verify that edit routes enforce per-user ownership.
    """
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Other User", "otheruser_edit@example.com", generate_password_hash("otherpass")),
    )
    conn.commit()
    other_user_id = cur.lastrowid
    cur = conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        (other_user_id, 10.00, "Other", "2026-01-15", "Other user expense"),
    )
    conn.commit()
    expense_id = cur.lastrowid
    conn.close()
    return expense_id


# ---------------------------------------------------------------------------
# GET /expenses/<id>/edit
# ---------------------------------------------------------------------------

class TestEditExpenseGet:
    def test_unauthenticated_get_redirects_to_login(self, client, test_expense):
        """GET /expenses/<id>/edit without a session must redirect to /login (302)."""
        response = client.get(f"/expenses/{test_expense}/edit")
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/login"

    def test_authenticated_get_own_expense_returns_200(self, auth_client, test_expense):
        """GET /expenses/<id>/edit for a user's own expense must return 200."""
        response = auth_client.get(f"/expenses/{test_expense}/edit")
        assert response.status_code == 200

    def test_authenticated_get_prefills_amount(self, auth_client, test_expense):
        """The edit form must pre-fill the amount field with the expense's current value."""
        response = auth_client.get(f"/expenses/{test_expense}/edit")
        body = response.data.decode()
        # The expense was created with amount=25.0; the template renders it as the input value
        assert "25.0" in body

    def test_authenticated_get_prefills_date(self, auth_client, test_expense):
        """The edit form must pre-fill the date field with the expense's current date."""
        response = auth_client.get(f"/expenses/{test_expense}/edit")
        body = response.data.decode()
        assert "2026-03-20" in body

    def test_authenticated_get_category_is_selected(self, auth_client, test_expense):
        """The edit form must mark the expense's current category as selected in the dropdown."""
        response = auth_client.get(f"/expenses/{test_expense}/edit")
        body = response.data.decode()
        # Template renders: <option value="Food" selected>Food</option>
        assert 'value="Food" selected' in body

    def test_authenticated_get_other_users_expense_returns_404(
        self, auth_client, other_user_expense
    ):
        """GET /expenses/<id>/edit for another user's expense must return 404."""
        response = auth_client.get(f"/expenses/{other_user_expense}/edit")
        assert response.status_code == 404

    def test_authenticated_get_nonexistent_id_returns_404(self, auth_client):
        """GET /expenses/99999/edit where id 99999 does not exist must return 404."""
        response = auth_client.get("/expenses/99999/edit")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# POST /expenses/<id>/edit — happy path
# ---------------------------------------------------------------------------

class TestEditExpensePostSuccess:
    def test_valid_post_redirects_to_profile(self, auth_client, test_expense):
        """A valid edit submission must redirect to /profile (302)."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "75.0",
            "category": "Transport",
            "date": "2026-04-01",
            "description": "Updated description",
        })
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/profile"

    def test_valid_post_updates_expense_row(self, auth_client, test_expense):
        """A valid edit submission must update the expense row with the new values."""
        auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "75.0",
            "category": "Transport",
            "date": "2026-04-01",
            "description": "Updated description",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT amount, category, date, description FROM expenses WHERE id = ?",
            (test_expense,),
        ).fetchone()
        conn.close()

        assert row["amount"] == 75.0
        assert row["category"] == "Transport"
        assert row["date"] == "2026-04-01"
        assert row["description"] == "Updated description"

    def test_no_description_stores_null_and_redirects(self, auth_client, test_expense):
        """Clearing description on edit must store NULL in DB and redirect to /profile (302)."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "30.0",
            "category": "Bills",
            "date": "2026-04-05",
            "description": "",
        })
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/profile"

        conn = get_db()
        row = conn.execute(
            "SELECT description FROM expenses WHERE id = ?", (test_expense,)
        ).fetchone()
        conn.close()
        assert row["description"] is None


# ---------------------------------------------------------------------------
# POST /expenses/<id>/edit — ownership enforcement
# ---------------------------------------------------------------------------

class TestEditExpenseOwnership:
    def test_post_to_other_users_expense_returns_404(
        self, auth_client, other_user_expense
    ):
        """POST /expenses/<id>/edit targeting another user's expense must return 404."""
        response = auth_client.post(f"/expenses/{other_user_expense}/edit", data={
            "amount": "999.0",
            "category": "Food",
            "date": "2026-04-01",
            "description": "Hijack attempt",
        })
        assert response.status_code == 404

    def test_post_to_other_users_expense_does_not_update_row(
        self, auth_client, other_user_expense
    ):
        """A 404 on another user's expense must leave that expense's data unchanged."""
        auth_client.post(f"/expenses/{other_user_expense}/edit", data={
            "amount": "999.0",
            "category": "Food",
            "date": "2026-04-01",
            "description": "Hijack attempt",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT amount, description FROM expenses WHERE id = ?",
            (other_user_expense,),
        ).fetchone()
        conn.close()

        assert row["amount"] == 10.00  # original value unchanged
        assert row["description"] == "Other user expense"


# ---------------------------------------------------------------------------
# POST /expenses/<id>/edit — validation failures
# ---------------------------------------------------------------------------

class TestEditExpensePostValidation:
    def test_missing_amount_returns_200_with_error(self, auth_client, test_expense):
        """Submitting edit with no amount must return 200 with an error message."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_zero_amount_returns_200_with_error(self, auth_client, test_expense):
        """amount=0 on edit must return 200 with an error."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "0",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_negative_amount_returns_200_with_error(self, auth_client, test_expense):
        """A negative amount on edit must return 200 with an error."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "-5",
            "category": "Food",
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "Amount must be a positive number" in response.data.decode()

    def test_invalid_category_returns_200_with_error(self, auth_client, test_expense):
        """A category not in the allowed list on edit must return 200 with an error."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "50.0",
            "category": "Luxury",  # not in CATEGORIES
            "date": "2026-03-20",
            "description": "Test",
        })
        assert response.status_code == 200
        assert "valid category" in response.data.decode()

    def test_invalid_date_returns_200_with_error(self, auth_client, test_expense):
        """A date string that does not match YYYY-MM-DD on edit must return 200 with an error."""
        response = auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "50.0",
            "category": "Food",
            "date": "20/03/2026",  # wrong format
            "description": "Test",
        })
        assert response.status_code == 200
        assert "valid date" in response.data.decode()

    def test_validation_error_does_not_update_row(self, auth_client, test_expense):
        """When edit validation fails, the original expense row must remain unchanged."""
        auth_client.post(f"/expenses/{test_expense}/edit", data={
            "amount": "0",  # invalid
            "category": "Food",
            "date": "2026-03-20",
            "description": "Should not persist",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT amount, description FROM expenses WHERE id = ?",
            (test_expense,),
        ).fetchone()
        conn.close()

        assert row["amount"] == 25.00  # original value
        assert row["description"] == "Original description"
