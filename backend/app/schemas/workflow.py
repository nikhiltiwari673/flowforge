import uuid
from datetime import datetime
from typing import Any, Literal

from croniter import croniter
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_cron(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not croniter.is_valid(cleaned):
        raise ValueError(
            "Invalid cron expression (use 5-field format like '*/5 * * * *')"
        )
    return cleaned


class WorkflowStep(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: Literal["log", "delay", "http_request"]
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = None
    steps: list[WorkflowStep] = Field(default_factory=list)
    max_retries: int = Field(default=2, ge=0, le=5)
    schedule_cron: str | None = Field(default=None, max_length=100)

    @field_validator("schedule_cron")
    @classmethod
    def validate_schedule_cron(cls, v: str | None) -> str | None:
        return _validate_cron(v)


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    status: Literal["draft", "active", "paused"] | None = None
    steps: list[WorkflowStep] | None = None
    max_retries: int | None = Field(default=None, ge=0, le=5)
    schedule_cron: str | None = Field(default=None, max_length=100)

    @field_validator("schedule_cron")
    @classmethod
    def validate_schedule_cron(cls, v: str | None) -> str | None:
        return _validate_cron(v)


class WorkflowResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: str | None
    status: str
    steps: list[dict[str, Any]]
    max_retries: int
    webhook_token: str | None = None
    schedule_cron: str | None = None
    next_run_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)