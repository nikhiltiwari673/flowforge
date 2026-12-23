import uuid

from fastapi.testclient import TestClient

from app.core.celery_app import celery_app
from app.main import app

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"rl_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Rate Limit Tester",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_manual_run_rate_limit():
    celery_app.conf.task_always_eager = True
    try:
        headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={"name": "Rate Limited Manual Workflow", "steps": []},
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf_id = wf_res.json()["id"]

        # First 10 requests should succeed with decrementing remaining quota
        for i in range(10):
            res = client.post(f"/api/v1/workflows/{wf_id}/run", headers=headers)
            assert res.status_code == 202
            assert res.headers["x-ratelimit-limit"] == "10"
            assert res.headers["x-ratelimit-remaining"] == str(9 - i)

        # 11th request within 60s window should return 429
        blocked_res = client.post(f"/api/v1/workflows/{wf_id}/run", headers=headers)
        assert blocked_res.status_code == 429
        assert "retry-after" in blocked_res.headers
    finally:
        celery_app.conf.task_always_eager = False


def test_webhook_rate_limit():
    celery_app.conf.task_always_eager = True
    try:
        headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={"name": "Rate Limited Webhook Workflow", "steps": []},
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf = wf_res.json()
        wf_id = wf["id"]
        token = wf["webhook_token"]

        client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"status": "active"},
            headers=headers,
        )

        for i in range(10):
            res = client.post(
                f"/api/v1/webhooks/{wf_id}",
                headers={"X-Webhook-Secret": token},
                json={"seq": i},
            )
            assert res.status_code == 202
            assert res.headers["x-ratelimit-remaining"] == str(9 - i)

        blocked_res = client.post(
            f"/api/v1/webhooks/{wf_id}",
            headers={"X-Webhook-Secret": token},
            json={"seq": 10},
        )
        assert blocked_res.status_code == 429
        assert "retry-after" in blocked_res.headers
    finally:
        celery_app.conf.task_always_eager = False


def test_analytics_summary_and_tenant_isolation():
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = False
    try:
        user_a_headers = create_user_and_get_headers()
        user_b_headers = create_user_and_get_headers()

        # 1. Create an active scheduled workflow that succeeds
        wf_ok = client.post(
            "/api/v1/workflows",
            json={
                "name": "Healthy Scheduled Workflow",
                "schedule_cron": "0 0 1 1 *",
                "steps": [
                    {"name": "Log", "type": "log", "config": {"message": "ok"}}
                ],
            },
            headers=user_a_headers,
        ).json()
        client.patch(
            f"/api/v1/workflows/{wf_ok['id']}",
            json={"status": "active"},
            headers=user_a_headers,
        )

        # 2. Create a draft workflow that fails immediately (max_retries=0)
        wf_fail = client.post(
            "/api/v1/workflows",
            json={
                "name": "Failing Workflow",
                "max_retries": 0,
                "steps": [
                    {
                        "name": "Missing URL",
                        "type": "http_request",
                        "config": {"method": "GET"},
                    }
                ],
            },
            headers=user_a_headers,
        ).json()

        # Trigger 1 passing run and 1 failing run
        assert (
            client.post(
                f"/api/v1/workflows/{wf_ok['id']}/run",
                headers=user_a_headers,
            ).status_code
            == 202
        )
        assert (
            client.post(
                f"/api/v1/workflows/{wf_fail['id']}/run",
                headers=user_a_headers,
            ).status_code
            == 202
        )

        # Verify User A's analytics summary
        summary_a_res = client.get("/api/v1/analytics/summary", headers=user_a_headers)
        assert summary_a_res.status_code == 200
        summary_a = summary_a_res.json()
        assert summary_a["total_workflows"] == 2
        assert summary_a["active_workflows"] == 1
        assert summary_a["scheduled_workflows"] == 1
        assert summary_a["total_runs"] == 2
        assert summary_a["completed_runs"] == 1
        assert summary_a["failed_runs"] == 1
        assert summary_a["in_progress_runs"] == 0
        assert summary_a["success_rate"] == 50.0
        assert summary_a["avg_duration_seconds"] is not None

        # Verify tenant isolation: User B should see all zeros
        summary_b_res = client.get("/api/v1/analytics/summary", headers=user_b_headers)
        assert summary_b_res.status_code == 200
        summary_b = summary_b_res.json()
        assert summary_b["total_workflows"] == 0
        assert summary_b["total_runs"] == 0
        assert summary_b["success_rate"] == 0.0
        assert summary_b["avg_duration_seconds"] is None

        # Pause scheduled test workflow to keep DB clean
        client.patch(
            f"/api/v1/workflows/{wf_ok['id']}",
            json={"status": "paused"},
            headers=user_a_headers,
        )
    finally:
        celery_app.conf.task_always_eager = False