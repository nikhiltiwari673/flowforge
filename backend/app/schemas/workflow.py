import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class WorkflowStep(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: Literal["log", "delay", "http_request"]
    config: dict[str, Any] = Field(default_factory=dict)

class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = None
    steps: list[WorkflowStep] = Field(default_factory=list)
    max_retries: int = Field(default=2, ge=0, le=5)


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    status: Literal["draft", "active", "paused"] | None = None
    steps: list[WorkflowStep] | None = None
    max_retries: int | None = Field(default=None, ge=0, le=5)


class WorkflowResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: str | None
    status: str
    steps: list[dict[str, Any]]
    max_retries: int
    webhook_token: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
