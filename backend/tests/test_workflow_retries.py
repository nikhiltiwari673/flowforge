import uuid

from fastapi.testclient import TestClient

from app.core.celery_app import celery_app
from app.main import app

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"retry_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Retry Tester",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_automatic_retry_recovers_on_second_attempt(monkeypatch):
    state = {"calls": 0}

    class DummyResponse:
        def __init__(self, status_code: int):
            self.status_code = status_code

    class FlakyClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, method, url, json=None, headers=None):
            state["calls"] += 1
            # 1st attempt fails with 503, 2nd attempt succeeds with 200
            return DummyResponse(503 if state["calls"] == 1 else 200)

    monkeypatch.setattr("app.tasks.workflow_tasks.httpx.Client", FlakyClient)

    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = False
    try:
        headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={
                "name": "Flaky API Workflow",
                "max_retries": 2,
                "steps": [
                    {
                        "name": "Flaky Call",
                        "type": "http_request",
                        "config": {"method": "GET", "url": "https://example.com/flaky"},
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
        assert data["status"] == "completed"
        assert data["attempt"] == 2
        assert "[WARN] Attempt 1 failed" in (data["logs"] or "")
        assert "-> 200" in (data["logs"] or "")
    finally:
        celery_app.conf.task_always_eager = False


def test_exhausted_retries_and_manual_replay(monkeypatch):
    state = {"status_code": 500}

    class DummyResponse:
        def __init__(self, status_code: int):
            self.status_code = status_code

    class ControlledClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, method, url, json=None, headers=None):
            return DummyResponse(state["status_code"])

    monkeypatch.setattr("app.tasks.workflow_tasks.httpx.Client", ControlledClient)

    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = False
    try:
        user_a_headers = create_user_and_get_headers()
        user_b_headers = create_user_and_get_headers()

        # 1. Create and activate workflow with max_retries=1 (total 2 attempts)
        wf_res = client.post(
            "/api/v1/workflows",
            json={
                "name": "Replayable Webhook Workflow",
                "max_retries": 1,
                "steps": [
                    {
                        "name": "Downstream Sync",
                        "type": "http_request",
                        "config": {"method": "POST", "url": "https://example.com/sync"},
                    }
                ],
            },
            headers=user_a_headers,
        )
        wf = wf_res.json()
        wf_id = wf["id"]
        webhook_token = wf["webhook_token"]

        client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"status": "active"},
            headers=user_a_headers,
        )

        # 2. Trigger via webhook while downstream returns 500 -> fails after 2 attempts
        trigger_res = client.post(
            f"/api/v1/webhooks/{wf_id}",
            headers={"X-Webhook-Secret": webhook_token},
            json={"order_id": "ORD-42"},
        )
        assert trigger_res.status_code == 202
        failed_run_id = trigger_res.json()["id"]

        failed_run = client.get(
            f"/api/v1/workflows/{wf_id}/runs/{failed_run_id}",
            headers=user_a_headers,
        ).json()
        assert failed_run["status"] == "failed"
        assert failed_run["attempt"] == 2
        assert failed_run["trigger_payload"] == {"order_id": "ORD-42"}

        # 3. Tenant isolation: User B cannot replay User A's failed run
        assert (
            client.post(
                f"/api/v1/workflows/{wf_id}/runs/{failed_run_id}/retry",
                headers=user_b_headers,
            ).status_code
            == 404
        )

        # 4. Downstream recovers -> User A manually replays failed run
        state["status_code"] = 200
        replay_res = client.post(
            f"/api/v1/workflows/{wf_id}/runs/{failed_run_id}/retry",
            headers=user_a_headers,
        )
        assert replay_res.status_code == 202
        replayed_run_id = replay_res.json()["id"]
        assert replayed_run_id != failed_run_id

        replayed_run = client.get(
            f"/api/v1/workflows/{wf_id}/runs/{replayed_run_id}",
            headers=user_a_headers,
        ).json()
        assert replayed_run["status"] == "completed"
        assert replayed_run["attempt"] == 1
        assert replayed_run["trigger_payload"] == {"order_id": "ORD-42"}
        assert "ORD-42" in (replayed_run["logs"] or "")

        # 5. Completed runs cannot be retried -> 400
        assert (
            client.post(
                f"/api/v1/workflows/{wf_id}/runs/{replayed_run_id}/retry",
                headers=user_a_headers,
            ).status_code
            == 400
        )
    finally:
        celery_app.conf.task_always_eager = False