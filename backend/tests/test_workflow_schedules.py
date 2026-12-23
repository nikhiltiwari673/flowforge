import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.main import app
from app.models.workflow import Workflow
from app.tasks.workflow_tasks import dispatch_scheduled_workflows

client = TestClient(app)


def create_user_and_get_headers() -> dict[str, str]:
    email = f"cron_{uuid.uuid4().hex[:8]}@flowforge.dev"
    password = "strongpassword123"

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Cron Tester",
            "password": password,
        },
    )
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_cron_validation_and_next_run_lifecycle():
    headers = create_user_and_get_headers()

    bad_res = client.post(
        "/api/v1/workflows",
        json={"name": "Invalid Cron", "schedule_cron": "not-a-cron"},
        headers=headers,
    )
    assert bad_res.status_code == 422

    create_res = client.post(
        "/api/v1/workflows",
        json={"name": "Every 5 Min", "schedule_cron": "*/5 * * * *"},
        headers=headers,
    )
    assert create_res.status_code == 201
    wf = create_res.json()
    wf_id = wf["id"]
    assert wf["schedule_cron"] == "*/5 * * * *"
    assert wf["next_run_at"] is None

    active_res = client.patch(
        f"/api/v1/workflows/{wf_id}",
        json={"status": "active"},
        headers=headers,
    )
    assert active_res.status_code == 200
    assert active_res.json()["next_run_at"] is not None

    pause_res = client.patch(
        f"/api/v1/workflows/{wf_id}",
        json={"status": "paused"},
        headers=headers,
    )
    assert pause_res.status_code == 200
    assert pause_res.json()["next_run_at"] is None


def test_dispatch_scheduled_workflows_executes_due_workflow():
    celery_app.conf.task_always_eager = True
    try:
        headers = create_user_and_get_headers()

        wf_res = client.post(
            "/api/v1/workflows",
            json={
                "name": "Scheduled Heartbeat",
                "schedule_cron": "* * * * *",
                "steps": [
                    {
                        "name": "Cron Log",
                        "type": "log",
                        "config": {"message": "Scheduled execution ok"},
                    }
                ],
            },
            headers=headers,
        )
        assert wf_res.status_code == 201
        wf_id = wf_res.json()["id"]

        client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"status": "active"},
            headers=headers,
        )

        db = SessionLocal()
        try:
            wf_obj = db.query(Workflow).filter(Workflow.id == uuid.UUID(wf_id)).first()
            assert wf_obj is not None
            wf_obj.next_run_at = datetime.now(timezone.utc) - timedelta(minutes=2)
            db.commit()
        finally:
            db.close()

        result = dispatch_scheduled_workflows()
        assert result["dispatched"] >= 1

        runs_res = client.get(f"/api/v1/workflows/{wf_id}/runs", headers=headers)
        assert runs_res.status_code == 200
        runs = runs_res.json()
        assert len(runs) == 1
        assert runs[0]["status"] == "completed"
        assert runs[0]["trigger_payload"] == {
            "trigger": "cron",
            "schedule": "* * * * *",
        }
        assert "[LOG] Cron Log: Scheduled execution ok" in (runs[0]["logs"] or "")

        wf_after = client.get(f"/api/v1/workflows/{wf_id}", headers=headers).json()
        next_run_dt = datetime.fromisoformat(
            wf_after["next_run_at"].replace("Z", "+00:00")
        )
        assert next_run_dt > datetime.now(timezone.utc)

        dispatch_scheduled_workflows()
        runs_after_second = client.get(
            f"/api/v1/workflows/{wf_id}/runs",
            headers=headers,
        ).json()
        assert len(runs_after_second) == 1

        client.patch(
            f"/api/v1/workflows/{wf_id}",
            json={"status": "paused"},
            headers=headers,
        )
    finally:
        celery_app.conf.task_always_eager = False