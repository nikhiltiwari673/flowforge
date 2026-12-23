from pydantic import BaseModel


class AnalyticsSummaryResponse(BaseModel):
    total_workflows: int
    active_workflows: int
    scheduled_workflows: int
    total_runs: int
    completed_runs: int
    failed_runs: int
    in_progress_runs: int
    success_rate: float
    avg_duration_seconds: float | None