import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"wf_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Workflow User",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_workflow_crud_flow():
    headers = create_user_and_get_headers()

    # 1. Create
    create_res = client.post(
        "/api/v1/workflows",
        json={"name": "Daily Email Digest", "description": "Sends summary at 9 AM"},
        headers=headers,
    )
    assert create_res.status_code == 201
    wf = create_res.json()
    wf_id = wf["id"]
    assert wf["name"] == "Daily Email Digest"
    assert wf["status"] == "draft"

    # 2. List
    list_res = client.get("/api/v1/workflows", headers=headers)
    assert list_res.status_code == 200
    assert any(item["id"] == wf_id for item in list_res.json())

    # 3. Get single
    get_res = client.get(f"/api/v1/workflows/{wf_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == wf_id

    # 4. Update (PATCH)
    patch_res = client.patch(
        f"/api/v1/workflows/{wf_id}",
        json={"status": "active", "name": "Daily Digest v2"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "active"
    assert patch_res.json()["name"] == "Daily Digest v2"

    # 5. Delete
    del_res = client.delete(f"/api/v1/workflows/{wf_id}", headers=headers)
    assert del_res.status_code == 204

    # 6. Confirm deleted
    after_del = client.get(f"/api/v1/workflows/{wf_id}", headers=headers)
    assert after_del.status_code == 404


def test_workflow_tenant_isolation():
    user_a_headers = create_user_and_get_headers()
    user_b_headers = create_user_and_get_headers()

    create_res = client.post(
        "/api/v1/workflows",
        json={"name": "User A Private Workflow"},
        headers=user_a_headers,
    )
    wf_id = create_res.json()["id"]

    assert client.get(f"/api/v1/workflows/{wf_id}", headers=user_b_headers).status_code == 404
    assert (
        client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"name": "Hacked"},
            headers=user_b_headers,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/workflows/{wf_id}", headers=user_b_headers).status_code == 404