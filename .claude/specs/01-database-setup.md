# Step 1 — Database Setup

## 1. Overview

This step replaces the stub functions in `database/db.py` with a working SQLite implementation. It is the foundational step of the project: every subsequent feature — user authentication, profile management, and expense tracking — depends on the database being correctly initialised and seeded before any route is served.

---

## 2. Depends On

None. This is the first step and has no prerequisites.

---

## 3. Routes

No new routes are introduced in this step. All existing placeholder routes in `app.py` remain unchanged.

---

## 4. Database Schema

### Table A: `users`

| Column | SQLite Type | Constraints |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `name` | TEXT | NOT NULL |
| `email` | TEXT | NOT NULL, UNIQUE |
| `password_hash` | TEXT | NOT NULL |
| `created_at` | TEXT | NOT NULL, DEFAULT `CURRENT_TIMESTAMP` |

### Table B: `expenses`

| Column | SQLite Type | Constraints |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `user_id` | INTEGER | NOT NULL, FOREIGN KEY → `users(id)` |
| `amount` | REAL | NOT NULL |
| `category` | TEXT | NOT NULL |
| `date` | TEXT | NOT NULL — must be stored as `YYYY-MM-DD` |
| `description` | TEXT | — |
| `created_at` | TEXT | NOT NULL, DEFAULT `CURRENT_TIMESTAMP` |

---

## 5. Functions to Implement (`database/db.py`)

### `get_db()`
- Opens `spendly.db` in the project root directory.
- Sets `connection.row_factory = sqlite3.Row` so columns are accessible by name.
- Executes `PRAGMA foreign_keys = ON` immediately after opening.
- Returns the connection object.

### `init_db()`
- Creates both tables (`users` and `expenses`) using `CREATE TABLE IF NOT EXISTS`.
- Safe to call multiple times without error or data loss.

### `seed_db()`
- Checks whether the `users` table already contains any rows.
- If rows exist, returns immediately (idempotent — no duplicate data on repeated runs).
- If the table is empty:
  - Inserts one demo user:
    - `name`: `Demo User`
    - `email`: `demo@spendly.com`
    - `password_hash`: result of hashing `demo123` with `werkzeug.security.generate_password_hash`
  - Inserts 8 sample expenses linked to the demo user's `id`, covering all 7 categories, with dates spread across the current month.

---

## 6. Changes to `app.py`

- Import `get_db`, `init_db`, and `seed_db` from `database.db`.
- After the `app` object is created, call `init_db()` and `seed_db()` inside an `app.app_context()` block so the database is fully ready before any route is served.

---

## 7. Files to Change

- `database/db.py`
- `app.py`

---

## 8. Files to Create

None.

---

## 9. Dependencies

No new pip packages. Use:

- `sqlite3` — Python standard library
- `werkzeug.security` — already listed in `requirements.txt`

---

## 10. Categories (Fixed List)

The only valid values for `expenses.category` are:

- Food
- Transport
- Bills
- Health
- Entertainment
- Shopping
- Other

---

## 11. Rules for Implementation

- No ORM, no SQLAlchemy — raw `sqlite3` only.
- All SQL queries must use parameterized placeholders (`?`) — never f-strings or string concatenation in SQL.
- `PRAGMA foreign_keys = ON` must be executed on every new connection inside `get_db()`.
- Store `amount` as `REAL`, not `INTEGER`.
- Hash passwords with `generate_password_hash` from `werkzeug.security`. Never store plaintext passwords.
- `seed_db()` must be idempotent — calling it multiple times must not insert duplicate data.
- Dates must always be stored and inserted in `YYYY-MM-DD` format.

---

## 12. Expected Behaviour

| Function | Expected behaviour when called correctly |
|---|---|
| `get_db()` | Returns an open `sqlite3.Connection` with `row_factory` set and foreign keys enabled |
| `init_db()` | Creates `users` and `expenses` tables if they do not already exist; no-op if they do |
| `seed_db()` | Inserts demo user + 8 expenses on first call; silently returns on all subsequent calls |

---

## 13. Error Handling Expectations

- **Duplicate email insert** → SQLite raises an `IntegrityError` due to the `UNIQUE` constraint on `users.email`. The caller is responsible for catching this.
- **Expense with invalid `user_id`** → SQLite raises an `IntegrityError` due to the foreign key constraint (enforcement requires `PRAGMA foreign_keys = ON` per connection).
- **Invalid or malformed queries** → Errors should propagate without being silently swallowed, so they surface clearly during development.

---

## 14. Definition of Done

- [ ] Database file (`spendly.db`) is created automatically on app startup
- [ ] Both `users` and `expenses` tables exist with the correct schema and constraints
- [ ] Demo user exists with a `werkzeug`-hashed password (not plaintext)
- [ ] 8 sample expenses exist, covering all 7 categories
- [ ] No duplicate seed data is inserted on repeated app restarts
- [ ] App starts without errors after changes to `app.py`
- [ ] Foreign key enforcement is active (inserting an expense with a non-existent `user_id` fails)
- [ ] All SQL queries use parameterized placeholders — no string formatting in SQL
