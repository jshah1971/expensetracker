# Step 4 — Profile Page (Hardcoded UI)

## Overview

This step replaces the `/profile` stub with a fully designed profile page showing static, hardcoded data. The goal is to establish the complete UI layout before any real DB queries are wired up in Step 05. Four sections are built: a user info card, a summary stats row, a transaction history table, and a category breakdown. Building the UI first lets the team validate the design in isolation and ensures templates are ready for the backend-connection step.

---

## Depends On

- Step 01 — Database setup (schema must exist)
- Step 02 — Registration (user accounts must be creatable)
- Step 03 — Login + Logout (session must be set; `/profile` must be a protected route)

---

## Routes

- `GET /profile`
  - Renders the profile page
  - Logged-in only — redirects to `/login` if the user is not authenticated

---

## Database Changes

- No database changes
- The existing `users` and `expenses` tables are sufficient
- No DB queries in this step — all data is hardcoded

---

## Templates

Create `templates/profile.html` — a full profile page extending `base.html`.

Must contain four sections:

1. **User info card** — avatar displaying the user's initials, name, email, and member-since date (all hardcoded values)
2. **Summary stats row** — total spent, number of transactions, and top category (all hardcoded values)
3. **Transaction history table** — list of recent expenses showing date, description, category badge, and amount (at least 3 hardcoded rows)
4. **Category breakdown** — per-category totals displayed as a simple list or progress-bar rows (at least 3 hardcoded categories)

---

## Files to Change

- `app.py` — replace the `/profile` stub with a real view function that:
  - Redirects unauthenticated users to `url_for("login")` if `session.get("user_id")` is absent
  - Passes hardcoded context variables — a `user` dict, a `stats` dict, an `expenses` list, and a `categories` list — to `profile.html`
  - Makes no DB queries

---

## Files to Create

- `templates/profile.html`

---

## New Dependencies

None.

---

## Rules for Implementation

- No SQLAlchemy or ORMs — use raw `sqlite3` via `get_db()` if any DB call is ever needed
- Parameterized queries only — never string-format SQL
- Authentication guard: check `session.get("user_id")`; if absent, `redirect(url_for("login"))`
- All data passed to the template must be hardcoded Python dicts/lists in `app.py` — no DB queries in this step
- Use CSS variables — never hardcode hex values
- No inline styles anywhere in `profile.html`
- All templates must extend `base.html`
- Category badges must use a CSS class, not inline colour styles
- Use `url_for()` for every internal link — never hardcode paths

---

## Definition of Done

- [ ] Visiting `/profile` without being logged in redirects to `/login`
- [ ] Visiting `/profile` while logged in returns HTTP 200
- [ ] The page displays a user info card with a name and email
- [ ] The page displays at least three summary stat values (e.g. total spent, transaction count, top category)
- [ ] The page displays a transaction history table with at least three hardcoded rows
- [ ] The page displays a category breakdown section with at least three categories
- [ ] The navbar shows the logged-in state (username + logout link)
- [ ] No hex colour values appear in `profile.html` — only CSS variables
