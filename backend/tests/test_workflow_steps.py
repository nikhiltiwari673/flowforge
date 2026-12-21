import uuid

from fastapi.testclient import TestClient

from app.core.celery_app import celery_app
from app.main import app

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"step_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Step Runner",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_dynamic_steps_log_delay_and_http(monkeypatch):
    class DummyResponse:
        status_code = 200

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, method, url, json=None, headers=None):
            return DummyResponse()

    monkeypatch.setattr("app.tasks.workflow_tasks.httpx.Client", DummyClient)

    celery_app.conf.task_always_eager = True
    try:
        headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={
                "name": "Multi-Step Pipeline",
                "description": "Runs log, delay, and mocked HTTP step",
                "steps": [
                    {
                        "name": "Init Log",
                        "type": "log",
                        "config": {"message": "Pipeline started"},
                    },
                    {
                        "name": "Quick Wait",
                        "type": "delay",
                        "config": {"seconds": 0.1},
                    },
                    {
                        "name": "Webhook Ping",
                        "type": "http_request",
                        "config": {"method": "GET", "url": "https://example.com/hook"},
                    },
                ],
            },
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf = wf_res.json()
        assert len(wf["steps"]) == 3
        wf_id = wf["id"]

        run_res = client.post(f"/api/v1/workflows/{wf_id}/run", headers=headers)
        assert run_res.status_code == 202
        run_id = run_res.json()["id"]

        get_run_res = client.get(
            f"/api/v1/workflows/{wf_id}/runs/{run_id}",
            headers=headers,
        )
        assert get_run_res.status_code == 200
        data = get_run_res.json()
        assert data["status"] == "completed"
        assert "[LOG] Init Log: Pipeline started" in data["logs"]
        assert "[DELAY] Quick Wait: waited 0.1s" in data["logs"]
        assert "[HTTP] Webhook Ping: GET https://example.com/hook -> 200" in data["logs"]
    finally:
        celery_app.conf.task_always_eager = False


def test_invalid_http_step_marks_run_failed():
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = False
    try:
        headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={
                "name": "Broken HTTP Workflow",
                "steps": [
                    {
                        "name": "Missing URL Step",
                        "type": "http_request",
                        "config": {"method": "GET"},
                    }
                ],
            },
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf_id = wf_res.json()["id"]

        run_res = client.post(f"/api/v1/workflows/{wf_id}/run", headers=headers)
        assert run_res.status_code == 202
        run_id = run_res.json()["id"]

        get_run_res = client.get(
            f"/api/v1/workflows/{wf_id}/runs/{run_id}",
            headers=headers,
        )
        assert get_run_res.status_code == 200
        data = get_run_res.json()
        assert data["status"] == "failed"
        assert "[ERROR]" in data["logs"]
        assert data["completed_at"] is not None
    finally:
        celery_app.conf.task_always_eager = False