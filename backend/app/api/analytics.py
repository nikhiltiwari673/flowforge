from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.workflow import Workflow
from app.models.workflow_run import WorkflowRun
from app.schemas.analytics import AnalyticsSummaryResponse

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def get_analytics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total_workflows = (
        db.query(func.count(Workflow.id))
        .filter(Workflow.owner_id == current_user.id)
        .scalar()
        or 0
    )
    active_workflows = (
        db.query(func.count(Workflow.id))
        .filter(
            Workflow.owner_id == current_user.id,
            Workflow.status == "active",
        )
        .scalar()
        or 0
    )
    scheduled_workflows = (
        db.query(func.count(Workflow.id))
        .filter(
            Workflow.owner_id == current_user.id,
            Workflow.status == "active",
            Workflow.schedule_cron.isnot(None),
        )
        .scalar()
        or 0
    )

    status_rows = (
        db.query(WorkflowRun.status, func.count(WorkflowRun.id))
        .filter(WorkflowRun.owner_id == current_user.id)
        .group_by(WorkflowRun.status)
        .all()
    )
    status_counts = {status_name: count for status_name, count in status_rows}

    completed_runs = status_counts.get("completed", 0)
    failed_runs = status_counts.get("failed", 0)
    in_progress_runs = (
        status_counts.get("pending", 0)
        + status_counts.get("running", 0)
        + status_counts.get("retrying", 0)
    )
    total_runs = sum(status_counts.values())

    terminal_runs = completed_runs + failed_runs
    success_rate = (
        round((completed_runs / terminal_runs) * 100.0, 2)
        if terminal_runs > 0
        else 0.0
    )

    avg_duration = (
        db.query(
            func.avg(
                func.extract(
                    "epoch",
                    WorkflowRun.completed_at - WorkflowRun.started_at,
                )
            )
        )
        .filter(
            WorkflowRun.owner_id == current_user.id,
            WorkflowRun.started_at.isnot(None),
            WorkflowRun.completed_at.isnot(None),
        )
        .scalar()
    )

    return AnalyticsSummaryResponse(
        total_workflows=total_workflows,
        active_workflows=active_workflows,
        scheduled_workflows=scheduled_workflows,
        total_runs=total_runs,
        completed_runs=completed_runs,
        failed_runs=failed_runs,
        in_progress_runs=in_progress_runs,
        success_rate=success_rate,
        avg_duration_seconds=(
            round(float(avg_duration), 2) if avg_duration is not None else None
        ),
    )