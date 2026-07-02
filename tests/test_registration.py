"""
Tests for POST /register (Step 2 — User Registration)

Spec:
  - GET /register renders the registration form (200)
  - POST with all valid fields creates a user row in `users` and redirects to /login (302)
  - Stored password is a werkzeug hash, never the plaintext value
  - POST with mismatched passwords returns 200 with "do not match" in the response
  - POST with a duplicate email returns 200 with "already registered" in the response
  - POST with any empty required field returns 200 with a validation error; no user row created
"""

import sqlite3
from urllib.parse import urlparse

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db


# ---------------------------------------------------------------------------
# GET /register
# ---------------------------------------------------------------------------

class TestRegisterGet:
    def test_get_register_returns_200(self, client):
        """GET /register is publicly accessible and returns 200."""
        response = client.get("/register")
        assert response.status_code == 200

    def test_get_register_renders_registration_form(self, client):
        """GET /register renders the form — title and Create account heading present."""
        response = client.get("/register")
        body = response.data.decode()
        assert "Create account" in body or "Create your account" in body


# ---------------------------------------------------------------------------
# POST /register — happy path
# ---------------------------------------------------------------------------

class TestRegisterPostSuccess:
    def test_valid_submission_redirects_to_login(self, client):
        """Submitting all valid fields must respond with 302 to /login."""
        response = client.post("/register", data={
            "name": "Alice Tester",
            "email": "alice@example.com",
            "password": "securepass1",
            "confirm_password": "securepass1",
        })
        assert response.status_code == 302
        assert urlparse(response.headers["Location"]).path == "/login"

    def test_valid_submission_inserts_user_row(self, client):
        """A successful registration must create exactly one row with the correct name and email."""
        client.post("/register", data={
            "name": "Bob Builder",
            "email": "bob@example.com",
            "password": "buildpass",
            "confirm_password": "buildpass",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT name, email FROM users WHERE email = ?",
            ("bob@example.com",),
        ).fetchone()
        conn.close()

        assert row is not None, "Expected a user row after successful registration"
        assert row["name"] == "Bob Builder"

    def test_password_is_stored_as_hash_not_plaintext(self, client):
        """The password stored in `password_hash` must be a werkzeug hash, not the raw string."""
        plaintext = "mypassword123"
        client.post("/register", data={
            "name": "Carol Hash",
            "email": "carol@example.com",
            "password": plaintext,
            "confirm_password": plaintext,
        })
        conn = get_db()
        row = conn.execute(
            "SELECT password_hash FROM users WHERE email = ?",
            ("carol@example.com",),
        ).fetchone()
        conn.close()

        assert row is not None
        # Must not store the raw password
        assert row["password_hash"] != plaintext
        # Must verify correctly against the raw password
        assert check_password_hash(row["password_hash"], plaintext)


# ---------------------------------------------------------------------------
# POST /register — validation failures
# ---------------------------------------------------------------------------

class TestRegisterPostValidation:
    def test_mismatched_passwords_returns_200_with_error(self, client):
        """Passwords that differ must return 200 with an error containing 'do not match'."""
        response = client.post("/register", data={
            "name": "Dave Mismatch",
            "email": "dave@example.com",
            "password": "password1",
            "confirm_password": "password2",
        })
        assert response.status_code == 200
        assert "do not match" in response.data.decode()

    def test_mismatched_passwords_does_not_create_user(self, client):
        """When passwords mismatch no user row must be inserted."""
        client.post("/register", data={
            "name": "Eve Mismatch",
            "email": "eve_mismatch@example.com",
            "password": "aaa",
            "confirm_password": "bbb",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            ("eve_mismatch@example.com",),
        ).fetchone()
        conn.close()
        assert row is None

    def test_duplicate_email_returns_200_with_error(self, client):
        """Registering with an already-used email must return 200 with 'already registered'."""
        # Insert a user directly so we control the duplicate email without relying on seed data
        conn = get_db()
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Original Frank", "frank@example.com", generate_password_hash("pass")),
        )
        conn.commit()
        conn.close()

        response = client.post("/register", data={
            "name": "Fake Frank",
            "email": "frank@example.com",
            "password": "pass",
            "confirm_password": "pass",
        })
        assert response.status_code == 200
        assert "already registered" in response.data.decode()

    def test_empty_name_returns_200_with_error(self, client):
        """Omitting the name field must return 200 and surface a validation error."""
        response = client.post("/register", data={
            "name": "",
            "email": "noname@example.com",
            "password": "pass",
            "confirm_password": "pass",
        })
        assert response.status_code == 200
        # The route returns "All fields are required." for any empty field
        assert "required" in response.data.decode().lower()

    def test_empty_email_returns_200_with_error(self, client):
        """Omitting the email field must return 200 and surface a validation error."""
        response = client.post("/register", data={
            "name": "No Email",
            "email": "",
            "password": "pass",
            "confirm_password": "pass",
        })
        assert response.status_code == 200
        assert "required" in response.data.decode().lower()

    def test_empty_password_returns_200_with_error(self, client):
        """Omitting the password field must return 200 and surface a validation error."""
        response = client.post("/register", data={
            "name": "No Pass",
            "email": "nopass@example.com",
            "password": "",
            "confirm_password": "",
        })
        assert response.status_code == 200
        assert "required" in response.data.decode().lower()

    def test_empty_confirm_password_returns_200_with_error(self, client):
        """Omitting confirm_password must return 200 and surface a validation error."""
        response = client.post("/register", data={
            "name": "No Confirm",
            "email": "noconfirm@example.com",
            "password": "pass",
            "confirm_password": "",
        })
        assert response.status_code == 200
        # Empty confirm_password triggers the "all fields required" branch
        assert "required" in response.data.decode().lower()

    def test_empty_fields_do_not_create_user(self, client):
        """When any required field is empty, no user row must be inserted."""
        email = "ghost_empty@example.com"
        client.post("/register", data={
            "name": "",
            "email": email,
            "password": "pass",
            "confirm_password": "pass",
        })
        conn = get_db()
        row = conn.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()
        assert row is None
