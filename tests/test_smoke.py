from uuid import uuid4

from app import create_app
from app.db import init_db

app = create_app("testing")
init_db(app)
client = app.test_client()

def test_register_works():
    unique_id = uuid4().hex
    response = client.post(
        "/register",
        json={
            "username": f"test-user-{unique_id}",
            "email": f"{unique_id}@example.com",
            "password": "test-password",
        },
    )
    assert response.status_code == 201

def test_login_works():
    unique_id = uuid4().hex
    credentials = {
        "username": f"test-user-{unique_id}",
        "email": f"{unique_id}@example.com",
        "password": "test-password",
    }
    client.post("/register", json=credentials)
    response = client.post("/login", json={
        "username": credentials["username"],
        "password": credentials["password"],
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data.get("token")
