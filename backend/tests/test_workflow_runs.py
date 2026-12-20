import uuid

from fastapi.testclient import TestClient

from app.core.celery_app import celery_app
from app.main import app

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"run_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Runner User",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_trigger_and_fetch_workflow_run():
    celery_app.conf.task_always_eager = True
    try:
        headers = create_user_and_get_headers()

        # 1. Create a workflow
        wf_res = client.post(
            "/api/v1/workflows",
            json={"name": "Async Test Workflow", "description": "Testing Celery run"},
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf_id = wf_res.json()["id"]

        # 2. Trigger run
        run_res = client.post(f"/api/v1/workflows/{wf_id}/run", headers=headers)
        assert run_res.status_code == 202
        run_id = run_res.json()["id"]

        # 3. Fetch single run and verify completed status + logs
        get_run_res = client.get(
            f"/api/v1/workflows/{wf_id}/runs/{run_id}",
            headers=headers,
        )
        assert get_run_res.status_code == 200
        run_data = get_run_res.json()
        assert run_data["status"] == "completed"
        assert "Workflow execution completed." in (run_data["logs"] or "")
        assert run_data["started_at"] is not None
        assert run_data["completed_at"] is not None

        # 4. List runs
        list_runs_res = client.get(f"/api/v1/workflows/{wf_id}/runs", headers=headers)
        assert list_runs_res.status_code == 200
        assert any(r["id"] == run_id for r in list_runs_res.json())
    finally:
        celery_app.conf.task_always_eager = False


def test_workflow_run_tenant_isolation():
    celery_app.conf.task_always_eager = True
    try:
        user_a_headers = create_user_and_get_headers()
        user_b_headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={"name": "User A Private Run Workflow"},
            headers=user_a_headers,
        )
        wf_id = wf_res.json()["id"]

        run_res = client.post(f"/api/v1/workflows/{wf_id}/run", headers=user_a_headers)
        run_id = run_res.json()["id"]

        # User B cannot trigger, list, or view User A's runs
        assert client.post(f"/api/v1/workflows/{wf_id}/run", headers=user_b_headers).status_code == 404
        assert client.get(f"/api/v1/workflows/{wf_id}/runs", headers=user_b_headers).status_code == 404
        assert client.get(f"/api/v1/workflows/{wf_id}/runs/{run_id}", headers=user_b_headers).status_code == 404
    finally:
        celery_app.conf.task_always_eager = False