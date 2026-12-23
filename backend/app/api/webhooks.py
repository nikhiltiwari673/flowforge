import secrets
import uuid
from typing import Any

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models.workflow import Workflow
from app.models.workflow_run import WorkflowRun
from app.schemas.workflow_run import WorkflowRunResponse
from app.tasks.workflow_tasks import execute_workflow_task

router = APIRouter(prefix="/api/v1/webhooks", tags=["Webhooks"])

WEBHOOK_RATE_LIMIT = 10
WEBHOOK_RATE_WINDOW = 60


@router.post(
    "/{workflow_id}",
    response_model=WorkflowRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def trigger_workflow_via_webhook(
    workflow_id: uuid.UUID,
    response: Response,
    x_webhook_secret: str | None = Header(default=None, alias="X-Webhook-Secret"),
    payload: dict[str, Any] | None = Body(default=None),
    db: Session = Depends(get_db),
):
    remaining, _ = check_rate_limit(
        key=f"webhook:{workflow_id}",
        limit=WEBHOOK_RATE_LIMIT,
        window_seconds=WEBHOOK_RATE_WINDOW,
    )
    response.headers["X-RateLimit-Limit"] = str(WEBHOOK_RATE_LIMIT)
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    if (
        not workflow.webhook_token
        or not x_webhook_secret
        or not secrets.compare_digest(workflow.webhook_token, x_webhook_secret)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret",
        )

    if workflow.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workflow must be active to accept webhook triggers",
        )

    run = WorkflowRun(
        workflow_id=workflow.id,
        owner_id=workflow.owner_id,
        status="pending",
        trigger_payload=payload,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    execute_workflow_task.delay(str(run.id), trigger_payload=payload)
    return run