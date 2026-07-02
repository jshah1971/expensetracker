import sqlite3
from datetime import date, datetime
from functools import wraps

from flask import Flask, abort, redirect, render_template, request, session, url_for

from database.db import create_user, get_db, init_db, seed_db
from database.queries import (
    delete_expense as _delete_expense,
    get_category_breakdown,
    get_expense_by_id,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
    insert_expense,
    update_expense,
    verify_login,
)

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-prod"

with app.app_context():
    init_db()
    seed_db()

CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not name or not email or not password or not confirm:
            return render_template("register.html", error="All fields are required.")
        if password != confirm:
            return render_template("register.html", error="Passwords do not match.")
        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Email already registered.")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user_id = verify_login(email, password)
        if user_id is not None:
            session["user_id"] = user_id
            return redirect(url_for("landing"))
        return render_template("login.html", error="Invalid email or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


def _first_of_month_n_ago(today, n):
    month = today.month - n
    year = today.year
    while month <= 0:
        month += 12
        year -= 1
    return date(year, month, 1)


@app.route("/profile")
@login_required
def profile():
    user_id = session["user_id"]
    today = date.today()

    date_from_str = request.args.get("date_from", "").strip()
    date_to_str = request.args.get("date_to", "").strip()

    date_from = None
    date_to = None
    filter_error = None

    if date_from_str:
        try:
            date_from = datetime.strptime(date_from_str, "%Y-%m-%d").date()
        except ValueError:
            date_from = None
            date_from_str = ""

    if date_to_str:
        try:
            date_to = datetime.strptime(date_to_str, "%Y-%m-%d").date()
        except ValueError:
            date_to = None
            date_to_str = ""

    if date_from and date_to and date_from > date_to:
        filter_error = "Start date must be before end date."
        date_from = None
        date_to = None
        date_from_str = ""
        date_to_str = ""

    df = date_from.isoformat() if date_from else None
    dt = date_to.isoformat() if date_to else None

    presets = {
        "this_month": {
            "date_from": date(today.year, today.month, 1).isoformat(),
            "date_to": today.isoformat(),
        },
        "last_3_months": {
            "date_from": _first_of_month_n_ago(today, 3).isoformat(),
            "date_to": today.isoformat(),
        },
        "last_6_months": {
            "date_from": _first_of_month_n_ago(today, 6).isoformat(),
            "date_to": today.isoformat(),
        },
    }

    active_preset = "all_time"
    if df == presets["this_month"]["date_from"] and dt == presets["this_month"]["date_to"]:
        active_preset = "this_month"
    elif df == presets["last_3_months"]["date_from"] and dt == presets["last_3_months"]["date_to"]:
        active_preset = "last_3_months"
    elif df == presets["last_6_months"]["date_from"] and dt == presets["last_6_months"]["date_to"]:
        active_preset = "last_6_months"
    elif df or dt:
        active_preset = "custom"

    user = get_user_by_id(user_id)
    stats = get_summary_stats(user_id, df, dt)
    transactions = get_recent_transactions(user_id, date_from=df, date_to=dt)
    categories = get_category_breakdown(user_id, df, dt)

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        date_from=date_from_str,
        date_to=date_to_str,
        presets=presets,
        active_preset=active_preset,
        filter_error=filter_error,
        today=today.isoformat(),
    )


@app.route("/analytics")
@login_required
def analytics():
    return render_template("analytics.html")


@app.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        amount_str = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        date_str = request.form.get("date", "").strip()
        description = request.form.get("description", "").strip() or None

        error = None
        amount = None
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            error = "Amount must be a positive number."

        if not error and category not in CATEGORIES:
            error = "Please select a valid category."

        if not error:
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                error = "Please enter a valid date (YYYY-MM-DD)."

        if error:
            return render_template(
                "add_expense.html",
                categories=CATEGORIES,
                error=error,
                form=request.form,
            )

        insert_expense(session["user_id"], amount, category, date_str, description)
        return redirect(url_for("profile"))

    return render_template("add_expense.html", categories=CATEGORIES, today=date.today().isoformat())


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(id):
    expense = get_expense_by_id(id, session["user_id"])
    if expense is None:
        abort(404)

    if request.method == "POST":
        amount_str = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        date_str = request.form.get("date", "").strip()
        description = request.form.get("description", "").strip() or None

        error = None
        amount = None
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            error = "Amount must be a positive number."

        if not error and category not in CATEGORIES:
            error = "Please select a valid category."

        if not error:
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                error = "Please enter a valid date (YYYY-MM-DD)."

        if error:
            return render_template(
                "edit_expense.html",
                categories=CATEGORIES,
                expense=expense,
                error=error,
                form=request.form,
            )

        update_expense(id, session["user_id"], amount, category, date_str, description)
        return redirect(url_for("profile"))

    return render_template("edit_expense.html", categories=CATEGORIES, expense=expense)


@app.route("/expenses/<int:id>/delete", methods=["POST"])
@login_required
def delete_expense(id):
    expense = get_expense_by_id(id, session["user_id"])
    if expense is None:
        abort(404)
    _delete_expense(id, session["user_id"])
    return redirect(url_for("profile"))


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port)
