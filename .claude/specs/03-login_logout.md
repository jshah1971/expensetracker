# Step 3 — Login and Logout

## Overview

This step converts the `/login` stub into a functional `POST` handler that verifies credentials against the `users` table, stores the authenticated user's `id` in `session["user_id"]`, and redirects to the landing page (until a dashboard route exists). It also implements `/logout`, which clears the session and redirects to `/`. After this step the app can distinguish logged-in users from guests. This is a prerequisite for all expense features.

---

## Depends On

- Step 01 — Database Setup (`users` table must exist)
- Step 02 — Registration (`create_user()` and password hashing must be in place; a user must exist to log in against)

---

## Routes

- `GET /login`
  - Renders the login form
  - Public — no login required

- `POST /login`
  - Receives form data (`email`, `password`)
  - Verifies credentials against the `users` table
  - On success: sets `session["user_id"]` and redirects to `url_for("landing")`
  - On failure: re-renders the login form with a generic error flash
  - Public — no login required

- `GET /logout`
  - Clears the session with `session.clear()`
  - Redirects to `url_for("landing")`
  - Public — no login required to log out

---

## Database Changes

- No new tables or columns — the `users` table from Step 01 already stores `email` and `password_hash`
- Add one new helper to `database/db.py`:
  - `get_user_by_email(email)`
    - Queries the `users` table by `email` using a parameterized query
    - Returns the matching user row or `None` if not found
    - Must live in `database/db.py` — never inline in the route function

---

## Templates

- Modify `templates/login.html`:
  - Add a `POST` form with `email` and `password` fields, each with the correct `name` attributes
  - Set form `action` to `{{ url_for('login') }}` and `method="post"`
  - Add a block to display flashed error messages (e.g. "Invalid email or password.")
  - Add a link to `/register` for users who do not yet have an account

---

## Files to Change

- `app.py` — implement `login()` as a `GET`+`POST` handler; implement `logout()`
- `database/db.py` — add `get_user_by_email()` helper
- `templates/login.html` — add `POST` form and flash message display

---

## Files to Create

None.

---

## New Dependencies

None. Uses:

- `werkzeug.security.check_password_hash` — already available
- Flask built-ins: `session`, `flash`, `redirect`, `url_for`, `request`

---

## Rules for Implementation

- No SQLAlchemy or ORMs — use raw `sqlite3` via `get_db()`
- Parameterized queries only — never use f-strings or string concatenation in SQL
- Verify passwords with `werkzeug.security.check_password_hash`
- The session key for the logged-in user must be `session["user_id"]` (integer)
- Use `flask.session` — do not roll a custom session mechanism
- On failed login show a generic flash error: `"Invalid email or password."` — do not reveal which field was wrong
- After successful login redirect to `url_for("landing")` until a dashboard route exists
- `logout()` must call `session.clear()` then redirect to `url_for("landing")`
- All templates must extend `base.html`
- Use CSS variables — never hardcode hex values
- Use `url_for()` for every internal link — never hardcode paths

---

## Definition of Done

- [ ] `GET /login` renders the login form with `email` and `password` fields
- [ ] Submitting with valid credentials (`demo@spendly.com` / `demo123`) sets `session["user_id"]` and redirects to `/`
- [ ] Submitting with a wrong password shows `"Invalid email or password."` flash and stays on the login page
- [ ] Submitting with an unregistered email shows the same generic error flash
- [ ] `GET /logout` clears the session and redirects to `/`
- [ ] After logout, `session["user_id"]` is no longer present
- [ ] The `/logout` route no longer returns the raw stub string
