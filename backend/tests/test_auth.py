import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_register_login_and_me():
    email = f"user_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    # 1. Register
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "FlowForge Tester",
            "password": password,
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["email"] == email

    # 2. Login
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert token

    # 3. Protected /me endpoint
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email


def test_duplicate_email_fails():
    email = f"dup_{uuid.uuid4().hex[:8]}@flowforge.dev"
    payload = {
        "email": email,
        "full_name": "Duplicate User",
        "password": "strongpassword123",
    }

    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 400


def test_invalid_login_fails():
    res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nonexistent@flowforge.dev",
            "password": "wrongpassword",
        },
    )
    assert res.status_code == 401


def test_me_without_token_fails():
    res = client.get("/api/v1/auth/me")
    assert res.status_code in (401, 403)