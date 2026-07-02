from database.queries import (
    get_category_breakdown,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
)


def test_get_user_by_id_valid(client, seed_user_id):
    user = get_user_by_id(seed_user_id)
    assert user["name"] == "Demo User"
    assert user["email"] == "demo@spendly.com"
    assert len(user["member_since"].split(" ")) == 2


def test_get_user_by_id_missing(client):
    assert get_user_by_id(999999) is None


def test_get_summary_stats_with_expenses(client, seed_user_id):
    stats = get_summary_stats(seed_user_id)
    assert stats["total_spent"] == 346.24
    assert stats["transaction_count"] == 8
    assert stats["top_category"] == "Bills"


def test_get_summary_stats_no_expenses(client, new_user_id):
    stats = get_summary_stats(new_user_id)
    assert stats == {"total_spent": 0, "transaction_count": 0, "top_category": "—"}


def test_get_recent_transactions_with_expenses(client, seed_user_id):
    transactions = get_recent_transactions(seed_user_id)
    assert len(transactions) == 8
    for tx in transactions:
        assert set(tx.keys()) == {"date", "description", "category", "amount"}
    dates = [tx["date"] for tx in transactions]
    assert dates == sorted(dates, reverse=True)


def test_get_recent_transactions_no_expenses(client, new_user_id):
    assert get_recent_transactions(new_user_id) == []


def test_get_category_breakdown_with_expenses(client, seed_user_id):
    breakdown = get_category_breakdown(seed_user_id)
    assert len(breakdown) == 7
    assert sum(item["pct"] for item in breakdown) == 100
    amounts = [item["amount"] for item in breakdown]
    assert amounts == sorted(amounts, reverse=True)
    assert breakdown[0]["name"] == "Bills"


def test_get_category_breakdown_no_expenses(client, new_user_id):
    assert get_category_breakdown(new_user_id) == []


def test_profile_route_unauthenticated(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_profile_route_authenticated(client):
    client.post("/login", data={"email": "demo@spendly.com", "password": "demo123"})
    response = client.get("/profile")
    assert response.status_code == 200

    body = response.data.decode("utf-8")
    assert "Demo User" in body
    assert "demo@spendly.com" in body
    assert "₹" in body
    assert "346.24" in body

    for category in ["Bills", "Food", "Transport", "Health", "Entertainment", "Shopping", "Other"]:
        assert category in body
