import uuid

from fastapi.testclient import TestClient

from app.core.celery_app import celery_app
from app.main import app

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"wh_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Webhook User",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_webhook_trigger_flow_and_guards():
    celery_app.conf.task_always_eager = True
    try:
        headers = create_user_and_get_headers()

        # 1. Create workflow (starts in draft status with a webhook_token)
        wf_res = client.post(
            "/api/v1/workflows",
            json={
                "name": "Payment Webhook Workflow",
                "steps": [
                    {
                        "name": "Log Event",
                        "type": "log",
                        "config": {"message": "Webhook received"},
                    }
                ],
            },
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf = wf_res.json()
        wf_id = wf["id"]
        token = wf["webhook_token"]
        assert token is not None

        # 2. Wrong secret -> 401
        bad_secret_res = client.post(
            f"/api/v1/webhooks/{wf_id}",
            headers={"X-Webhook-Secret": "wrong-secret"},
            json={"event": "test"},
        )
        assert bad_secret_res.status_code == 401

        # 3. Draft workflow with valid secret -> 400
        draft_res = client.post(
            f"/api/v1/webhooks/{wf_id}",
            headers={"X-Webhook-Secret": token},
            json={"event": "test"},
        )
        assert draft_res.status_code == 400

        # 4. Activate workflow
        patch_res = client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"status": "active"},
            headers=headers,
        )
        assert patch_res.status_code == 200

        # 5. Active workflow + valid secret -> 202 and executes with payload
        trigger_res = client.post(
            f"/api/v1/webhooks/{wf_id}",
            headers={"X-Webhook-Secret": token},
            json={"event": "payment.success", "amount": 1999},
        )
        assert trigger_res.status_code == 202
        run_id = trigger_res.json()["id"]

        run_res = client.get(
            f"/api/v1/workflows/{wf_id}/runs/{run_id}",
            headers=headers,
        )
        assert run_res.status_code == 200
        run_data = run_res.json()
        assert run_data["status"] == "completed"
        assert "payment.success" in (run_data["logs"] or "")
        assert "[LOG] Log Event: Webhook received" in (run_data["logs"] or "")
    finally:
        celery_app.conf.task_always_eager = False


def test_webhook_token_rotation_and_isolation():
    celery_app.conf.task_always_eager = True
    try:
        user_a_headers = create_user_and_get_headers()
        user_b_headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={"name": "Rotatable Webhook Workflow"},
            headers=user_a_headers,
        )
        wf = wf_res.json()
        wf_id = wf["id"]
        old_token = wf["webhook_token"]

        client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"status": "active"},
            headers=user_a_headers,
        )

        # User B cannot rotate User A's webhook token
        assert (
            client.post(
                f"/api/v1/workflows/{wf_id}/webhook/rotate",
                headers=user_b_headers,
            ).status_code
            == 404
        )

        # User A rotates token
        rotate_res = client.post(
            f"/api/v1/workflows/{wf_id}/webhook/rotate",
            headers=user_a_headers,
        )
        assert rotate_res.status_code == 200
        new_token = rotate_res.json()["webhook_token"]
        assert new_token != old_token

        # Old token fails (401), new token succeeds (202)
        assert (
            client.post(
                f"/api/v1/webhooks/{wf_id}",
                headers={"X-Webhook-Secret": old_token},
            ).status_code
            == 401
        )
        assert (
            client.post(
                f"/api/v1/webhooks/{wf_id}",
                headers={"X-Webhook-Secret": new_token},
            ).status_code
            == 202
        )
    finally:
        celery_app.conf.task_always_eager = False