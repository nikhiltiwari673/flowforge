import uuid
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.workflow import Workflow
from app.schemas.workflow import WorkflowCreate, WorkflowResponse, WorkflowUpdate

from app.models.workflow_run import WorkflowRun
from app.schemas.workflow_run import WorkflowRunResponse
from app.tasks.workflow_tasks import execute_workflow_task
from app.core.cron import compute_next_run

from fastapi import APIRouter, Depends, HTTPException, Response, status
from app.core.rate_limit import check_rate_limit


router = APIRouter(prefix="/api/v1/workflows", tags=["Workflows"])

@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: WorkflowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = Workflow(
        owner_id=current_user.id,
        name=payload.name,
        description=payload.description,
        steps=[step.model_dump() for step in payload.steps],
        max_retries=payload.max_retries,
        schedule_cron=payload.schedule_cron,
    next_run_at=None,
    )
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    return workflow


@router.get("", response_model=list[WorkflowResponse])
def list_workflows(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Workflow)
        .filter(Workflow.owner_id == current_user.id)
        .order_by(Workflow.created_at.desc())
        .all()
    )


@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(
    workflow_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )
    return workflow


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
def update_workflow(
    workflow_id: uuid.UUID,
    payload: WorkflowUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workflow, field, value)
    if "schedule_cron" in update_data or "status" in update_data:
        if workflow.status == "active" and workflow.schedule_cron:
            workflow.next_run_at = compute_next_run(workflow.schedule_cron)
        else:
            workflow.next_run_at = None
    db.commit()
    db.refresh(workflow)
    return workflow


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workflow(
    workflow_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    db.delete(workflow)
    db.commit()
    return None

@router.post(
    "/{workflow_id}/run",
    response_model=WorkflowRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def trigger_workflow_run(
    workflow_id: uuid.UUID,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    remaining, _ = check_rate_limit(
        key=f"manual:{current_user.id}:{workflow_id}",
        limit=10,
        window_seconds=60,
    )
    response.headers["X-RateLimit-Limit"] = "10"
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    run = WorkflowRun(
        workflow_id=workflow.id,
        owner_id=current_user.id,
        status="pending",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    execute_workflow_task.delay(str(run.id))
    return run

@router.get("/{workflow_id}/runs", response_model=list[WorkflowRunResponse])
def list_workflow_runs(
    workflow_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    return (
        db.query(WorkflowRun)
        .filter(
            WorkflowRun.workflow_id == workflow.id,
            WorkflowRun.owner_id == current_user.id,
        )
        .order_by(WorkflowRun.created_at.desc())
        .all()
    )


@router.get("/{workflow_id}/runs/{run_id}", response_model=WorkflowRunResponse)
def get_workflow_run(
    workflow_id: uuid.UUID,
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    run = (
        db.query(WorkflowRun)
        .filter(
            WorkflowRun.id == run_id,
            WorkflowRun.workflow_id == workflow_id,
            WorkflowRun.owner_id == current_user.id,
        )
        .first()
    )
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow run not found",
        )
    return run
@router.post("/{workflow_id}/webhook/rotate", response_model=WorkflowResponse)
def rotate_webhook_token(
    workflow_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id, Workflow.owner_id == current_user.id)
        .first()
    )
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found",
        )

    workflow.webhook_token = secrets.token_urlsafe(32)
    db.commit()
    db.refresh(workflow)
    return workflow

@router.post(
    "/{workflow_id}/runs/{run_id}/retry",
    response_model=WorkflowRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_failed_workflow_run(
    workflow_id: uuid.UUID,
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    old_run = (
        db.query(WorkflowRun)
        .filter(
            WorkflowRun.id == run_id,
            WorkflowRun.workflow_id == workflow_id,
            WorkflowRun.owner_id == current_user.id,
        )
        .first()
    )
    if not old_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow run not found",
        )

    if old_run.status != "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only failed runs can be retried",
        )

    new_run = WorkflowRun(
        workflow_id=old_run.workflow_id,
        owner_id=current_user.id,
        status="pending",
        trigger_payload=old_run.trigger_payload,
    )
    db.add(new_run)
    db.commit()
    db.refresh(new_run)

    execute_workflow_task.delay(
        str(new_run.id),
        trigger_payload=new_run.trigger_payload,
    )
    return new_run