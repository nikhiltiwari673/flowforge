import time
import uuid
from datetime import datetime, timezone

import httpx

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.workflow import Workflow
from app.models.workflow_run import WorkflowRun


def _execute_step(step: dict) -> str:
    step_type = step.get("type")
    step_name = step.get("name", "unnamed")
    config = step.get("config", {})

    if step_type == "log":
        message = config.get("message", "")
        return f"[LOG] {step_name}: {message}"

    if step_type == "delay":
        seconds = min(float(config.get("seconds", 1)), 10.0)
        time.sleep(seconds)
        return f"[DELAY] {step_name}: waited {seconds}s"

    if step_type == "http_request":
        method = str(config.get("method", "GET")).upper()
        url = config.get("url")
        if not url:
            raise ValueError(f"Step '{step_name}' is missing 'url' in config")

        with httpx.Client(timeout=10.0) as client:
            response = client.request(
                method=method,
                url=url,
                json=config.get("body"),
                headers=config.get("headers"),
            )
        return f"[HTTP] {step_name}: {method} {url} -> {response.status_code}"

    raise ValueError(f"Unsupported step type: {step_type}")


@celery_app.task(name="execute_workflow_task")
def execute_workflow_task(
    run_id: str,
    trigger_payload: dict | None = None,
) -> dict[str, str]:
    db = SessionLocal()
    run = None
    try:
        run = (
            db.query(WorkflowRun)
            .filter(WorkflowRun.id == uuid.UUID(run_id))
            .first()
        )
        if not run:
            return {"status": "not_found", "run_id": run_id}

        workflow = (
            db.query(Workflow)
            .filter(Workflow.id == run.workflow_id)
            .first()
        )
        if not workflow:
            raise ValueError("Parent workflow not found")

        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        run.logs = f"[INFO] Started workflow '{workflow.name}' ({len(workflow.steps)} steps)\n"
        if trigger_payload is not None:
            run.logs += f"[INFO] Trigger payload: {trigger_payload}\n"
        db.commit()

        for idx, step in enumerate(workflow.steps, start=1):
            step_log = _execute_step(step)
            run.logs += f"Step {idx}: {step_log}\n"
            db.commit()

        run.logs += "[INFO] Workflow execution completed.\n"
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()

        return {"status": "completed", "run_id": run_id}

    except Exception as exc:
        if run is not None:
            run.status = "failed"
            run.logs = (run.logs or "") + f"[ERROR] Execution failed: {exc}\n"
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
        raise
    finally:
        db.close()