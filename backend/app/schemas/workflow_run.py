import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WorkflowRunResponse(BaseModel):
    id: uuid.UUID
    workflow_id: uuid.UUID
    owner_id: uuid.UUID
    status: str
    logs: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    