# Step 2 — User Registration

## Overview

This step upgrades the existing stub `GET /register` route into a fully functional registration flow that handles both `GET` and `POST`. The form accepts four fields: `name`, `email`, `password`, and `confirm_password`. On successful registration the user is shown a success flash message and redirected to `/login`. This route is the entry point for all authenticated features — no user can log in, view a profile, or track expenses until they have registered.

---

## Depends On

- Step 01 — Database setup (`users` table, `get_db()`)

---

## Routes

- `GET /register`
  - Renders the registration form
  - Public — no login required
  - Already exists as a stub; upgrade it to support `POST` as well

- `POST /register`
  - Receives form data (`name`, `email`, `password`, `confirm_password`)
  - Validates input server-side
  - On success: inserts a new user and redirects to `/login`
  - On failure: re-renders the form with a flashed error message
  - Public — no login required

---

## Database Changes

- No new tables or columns — the existing `users` table covers all requirements
- Add one new helper to `database/db.py`:
  - `create_user(name, email, password)`
    - Hashes `password` with `werkzeug.security.generate_password_hash`
    - Inserts a row into `users` using parameterized SQL
    - Returns the new user's `id`
    - Raises `sqlite3.IntegrityError` if the email is already taken (enforced by the `UNIQUE` constraint on `users.email`)

---

## Templates

- Modify `templates/register.html`:
  - Set the form `action` to `{{ url_for('register') }}` and `method="post"`
  - Add `name` attributes to all inputs: `name`, `email`, `password`, `confirm_password`
  - Add a block to display flashed error messages (e.g. "Email already registered", "Passwords do not match", "All fields are required")
  - Keep all existing visual design unchanged — do not alter layout, classes, or CSS

---

## Files to Change

- `app.py` — upgrade `register()` to handle `GET` and `POST`; add `flash`, `redirect`, and validation logic; set `app.secret_key`
- `database/db.py` — add `create_user()` helper
- `templates/register.html` — wire up form `action`/`method` and flash message display

---

## Files to Create

None.

---

## New Dependencies

None. Uses:

- `werkzeug.security` — already installed
- Flask built-ins: `flash`, `redirect`, `url_for`, `request`

---

## Rules for Implementation

- No SQLAlchemy or ORMs — raw `sqlite3` only
- Parameterized queries only — never use f-strings or string concatenation in SQL
- Hash passwords with `werkzeug.security.generate_password_hash` — never store plaintext
- `app.secret_key` must be set in `app.py` for `flash()` to work — use a hardcoded dev string for now
- Server-side validation must check in this exact order:
  1. All fields are non-empty
  2. `password == confirm_password`
  3. Email is not already registered (catch `sqlite3.IntegrityError` from `create_user()`)
- On any validation failure: re-render the form with a flashed error — do not redirect
- On success: flash a success message and redirect to `url_for('login')`
- Use `abort(405)` if an unsupported HTTP method reaches the route
- All templates must extend `base.html`
- Use CSS variables — never hardcode hex values
- Use `url_for()` for every internal link — never hardcode URLs

---

## Definition of Done

- [ ] `GET /register` renders the registration form without errors
- [ ] Submitting with all valid fields creates a new user in `users` and redirects to `/login`
- [ ] Submitting with mismatched passwords re-renders the form with an error and makes no DB insert
- [ ] Submitting with an already-registered email re-renders with "Email already registered"
- [ ] Submitting with any empty field re-renders with a validation error
- [ ] Password is stored as a hash — never plaintext — verifiable by inspecting `spendly.db`
- [ ] No duplicate user is created on repeated valid submissions with the same email
