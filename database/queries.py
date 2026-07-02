from datetime import datetime

from werkzeug.security import check_password_hash

from database.db import get_db


def _date_clause(date_from, date_to):
    if date_from and date_to:
        return " AND date BETWEEN ? AND ?", (date_from, date_to)
    return "", ()


def get_user_by_id(user_id):
    conn = get_db()
    row = conn.execute(
        "SELECT name, email, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()

    if row is None:
        return None

    created = datetime.strptime(row["created_at"][:10], "%Y-%m-%d")
    return {
        "name": row["name"],
        "email": row["email"],
        "member_since": created.strftime("%B %Y"),
    }


def get_summary_stats(user_id, date_from=None, date_to=None):
    conn = get_db()
    clause, extra = _date_clause(date_from, date_to)
    total_row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS cnt "
        f"FROM expenses WHERE user_id = ?{clause}",
        (user_id,) + extra,
    ).fetchone()
    top_row = conn.execute(
        "SELECT category FROM expenses WHERE user_id = ?"
        f"{clause} GROUP BY category ORDER BY SUM(amount) DESC LIMIT 1",
        (user_id,) + extra,
    ).fetchone()
    conn.close()

    if total_row["cnt"] == 0:
        return {"total_spent": 0, "transaction_count": 0, "top_category": "—"}

    return {
        "total_spent": round(total_row["total"], 2),
        "transaction_count": total_row["cnt"],
        "top_category": top_row["category"] if top_row else "—",
    }


def get_recent_transactions(user_id, limit=10, date_from=None, date_to=None):
    conn = get_db()
    clause, extra = _date_clause(date_from, date_to)
    rows = conn.execute(
        "SELECT id, date, description, category, amount FROM expenses "
        f"WHERE user_id = ?{clause} ORDER BY date DESC, id DESC LIMIT ?",
        (user_id,) + extra + (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_category_breakdown(user_id, date_from=None, date_to=None):
    conn = get_db()
    clause, extra = _date_clause(date_from, date_to)
    rows = conn.execute(
        "SELECT category, SUM(amount) AS cat_total FROM expenses "
        f"WHERE user_id = ?{clause} GROUP BY category ORDER BY cat_total DESC",
        (user_id,) + extra,
    ).fetchall()
    conn.close()

    if not rows:
        return []

    grand_total = sum(row["cat_total"] for row in rows)
    breakdown = [
        {
            "name": row["category"],
            "amount": round(row["cat_total"], 2),
            "pct": int((row["cat_total"] / grand_total) * 100),
        }
        for row in rows
    ]

    remainder = 100 - sum(item["pct"] for item in breakdown)
    if remainder != 0:
        breakdown[0]["pct"] += remainder

    return breakdown


def verify_login(email, password):
    conn = get_db()
    user = conn.execute(
        "SELECT id, password_hash FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        return user["id"]
    return None


def insert_expense(user_id, amount, category, date, description):
    conn = get_db()
    conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, date, description),
    )
    conn.commit()
    conn.close()


def get_expense_by_id(expense_id, user_id):
    conn = get_db()
    row = conn.execute(
        "SELECT id, amount, category, date, description FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_expense(expense_id, user_id, amount, category, date, description):
    conn = get_db()
    conn.execute(
        "UPDATE expenses SET amount = ?, category = ?, date = ?, description = ? "
        "WHERE id = ? AND user_id = ?",
        (amount, category, date, description, expense_id, user_id),
    )
    conn.commit()
    conn.close()


def delete_expense(expense_id, user_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id),
    )
    conn.commit()
    conn.close()
