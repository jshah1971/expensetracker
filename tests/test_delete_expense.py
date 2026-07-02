"""
Tests for POST /expenses/<id>/delete (Step 9 — Delete Expense)

Spec:
  - POST is protected: unauthenticated requests redirect to /login (302)
  - POST authenticated, own expense: deletes the row and redirects to /profile (302)
  - POST authenticated, other user's expense: 404; the row must remain in the DB
  - POST authenticated, non-existent id: 404
  - GET /expenses/<id>/delete: 405 Method Not Allowed (route only accepts POST)
"""

from urllib.parse import urlparse

import pytest
from werkzeug.security import generate_password_hash

from database.db import get_db


# ---------------------------------------------------------------------------
# Local fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def test_user(client):
    """Creates an isolated test user; returns their id."""
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Delete Test User", "deleteuser@example.com", generate_password_hash("deletepass")),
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
        (test_user, 40.00, "Shopping", "2026-03-15", "Test item"),
    )
    conn.commit()
    expense_id = cur.lastrowid
    conn.close()
    return expense_id


@pytest.fixture
def other_user_expense(client):
    """Creates a second user with one expense; returns that expense's id.

    Used to verify that the delete route enforces per-user ownership.
    """
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Other Delete User", "otheruser_del@example.com", generate_password_hash("otherpass")),
    )
    conn.commit()
    other_user_id = cur.lastrowid
    cur = conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        (other_user_id, 15.00, "Other", "2026-02-01", "Other user item"),
    )
    conn.commit()
    expense_id = cur.lastrowid
    conn.close()
    return expense_id


# ---------------------------------------------------------------------------
# Auth guard
# ---------------------------------------------------------------------------

class TestDeleteExpenseAuth:
    def test_unauthenticated_post_redirects_to_login(self, client, test_expense):
        """POST /expenses/<id>/delete without a session must redirect to /login (302)."""
        response = client.post(f"/expenses/{test_expense}/delete")
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/login"

    def test_unauthenticated_post_does_not_delete_row(self, client, test_expense):
        """An unauthenticated delete attempt must not remove the expense row."""
        client.post(f"/expenses/{test_expense}/delete")
        conn = get_db()
        row = conn.execute(
            "SELECT id FROM expenses WHERE id = ?", (test_expense,)
        ).fetchone()
        conn.close()
        assert row is not None


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

class TestDeleteExpenseSuccess:
    def test_delete_own_expense_redirects_to_profile(self, auth_client, test_expense):
        """POST /expenses/<id>/delete for a user's own expense must redirect to /profile (302)."""
        response = auth_client.post(f"/expenses/{test_expense}/delete")
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/profile"

    def test_delete_own_expense_removes_row_from_db(self, auth_client, test_expense):
        """After a successful delete, the expense row must no longer exist in the database."""
        auth_client.post(f"/expenses/{test_expense}/delete")
        conn = get_db()
        row = conn.execute(
            "SELECT id FROM expenses WHERE id = ?", (test_expense,)
        ).fetchone()
        conn.close()
        assert row is None, "Expense row should be removed after deletion"


# ---------------------------------------------------------------------------
# Ownership enforcement
# ---------------------------------------------------------------------------

class TestDeleteExpenseOwnership:
    def test_delete_other_users_expense_returns_404(
        self, auth_client, other_user_expense
    ):
        """POST /expenses/<id>/delete targeting another user's expense must return 404."""
        response = auth_client.post(f"/expenses/{other_user_expense}/delete")
        assert response.status_code == 404

    def test_delete_other_users_expense_leaves_row_intact(
        self, auth_client, other_user_expense
    ):
        """A 404 on another user's expense must leave the row untouched in the database."""
        auth_client.post(f"/expenses/{other_user_expense}/delete")
        conn = get_db()
        row = conn.execute(
            "SELECT id FROM expenses WHERE id = ?", (other_user_expense,)
        ).fetchone()
        conn.close()
        assert row is not None, "Other user's expense must not be deleted"


# ---------------------------------------------------------------------------
# Non-existent id
# ---------------------------------------------------------------------------

class TestDeleteExpenseNotFound:
    def test_delete_nonexistent_expense_returns_404(self, auth_client):
        """POST /expenses/99999/delete where id 99999 does not exist must return 404."""
        response = auth_client.post("/expenses/99999/delete")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Method enforcement
# ---------------------------------------------------------------------------

class TestDeleteExpenseMethodGuard:
    def test_get_request_returns_405(self, auth_client, test_expense):
        """GET /expenses/<id>/delete must be refused with 405 Method Not Allowed.

        The route is registered with methods=['POST'] only. Flask returns 405
        for any other HTTP method.
        """
        response = auth_client.get(f"/expenses/{test_expense}/delete")
        assert response.status_code == 405

    def test_get_request_unauthenticated_returns_405(self, client, test_expense):
        """GET /expenses/<id>/delete unauthenticated must also return 405.

        Method enforcement happens before auth when the route does not
        register the method at all — Flask rejects the method at the routing
        layer before the login_required decorator runs.
        """
        response = client.get(f"/expenses/{test_expense}/delete")
        assert response.status_code == 405
