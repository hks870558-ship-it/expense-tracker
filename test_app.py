import pytest 
from app import app , init_db

@pytest.fixture
def client():
    app.config["TESTING"] = True
    init_db()

    with app.test_client() as client:
        yield client

def test_register_and_login(client):
    res = client.post("/api/register", json={
        "username": "harsh",
        "email":"harsh@example.com",
        "password":"password123"
    })
    assert res.status_code in [201, 400, 409]

    login_res = client.post("/api/login", json={
        "email" : "harsh@example.com" ,
        "password" : "password123"
    })

    assert login_res.status_code == 200

def test_get_and_add_expenses(client):
    client.post("/api/login", json={
        "email":"harsh@example.com",
        "password": "password123"
    })

    post_res = client.post("/api/expenses", json={
        "title": "Morning Tea",
        "amount" : 50,
        "category":"Food",
        "expense_date": "2026-12-27"

    })

    assert post_res.status_code == 201, post_res.get_json()

    assert post_res.status_code == 201
    get_res = client.get("/api/expenses?category=Food&month=2026-12")
    assert get_res.status_code == 200
    assert len(get_res.get_json()) >= 1

def test_budget_and_summary_alert(client):
    client.post("/api/login", json={
        "email":"harsh@example.com",
        "password":"password123"
    })
    b_res = client.post("/api/budgets", json={
        "category" : "Food",
        "monthly_limit" : 100
    })

    assert b_res.status_code == 200
    s_res = client.get("/api/summary")
    data = s_res.get_json()
    assert any(item["category"] == "Food" and item["alert"] is True for item in data)