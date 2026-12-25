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