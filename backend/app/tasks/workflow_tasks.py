import time
import uuid
from datetime import datetime, timezone

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.workflow_run import WorkflowRun


@celery_app.task(name="execute_workflow_task")
def execute_workflow_task(run_id: str) -> dict[str, str]:
    db = SessionLocal()
    try:
        run = (
            db.query(WorkflowRun)
            .filter(WorkflowRun.id == uuid.UUID(run_id))
            .first()
        )
        if not run:
            return {"status": "not_found", "run_id": run_id}

        # 1. Mark as running
        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        run.logs = "[INFO] Workflow execution started.\n"
        db.commit()

        # 2. Simulate workflow execution (yahan aage real steps chalenge)
        time.sleep(2)
        run.logs += "[INFO] Step 1 executed successfully.\n"
        run.logs += "[INFO] Workflow execution completed.\n"

        # 3. Mark as completed
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()

        return {"status": "completed", "run_id": run_id}

    except Exception as exc:
        if "run" in locals() and run is not None:
            run.status = "failed"
            run.logs = (run.logs or "") + f"[ERROR] Execution failed: {exc}\n"
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
        raise
    finally:
        db.close()