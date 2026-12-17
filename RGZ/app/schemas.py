from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

class CreateApplication(BaseModel):
    model_config = ConfigDict(extra='forbid')
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=200, pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    program: str = Field(min_length=1, max_length=150)
    exam_score: int = Field(ge=0, le=300)
    documents_complete: bool
    consent: bool

class ActionInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    comment: str | None = Field(default=None, max_length=2000)
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=200, pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    program: str | None = Field(default=None, min_length=1, max_length=150)
    exam_score: int | None = Field(default=None, ge=0, le=300)
    documents_complete: bool | None = None
    consent: bool | None = None

class ApplicationOut(CreateApplication):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    number: str
    status: str
    created_at: datetime
    updated_at: datetime
    documents_result: bool | None
    scores_result: bool | None

class ApplicationList(BaseModel):
    items: list[ApplicationOut]
    total: int

class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    application_id: UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime

class ActionsOut(BaseModel):
    actions: list[str]

class HealthOut(BaseModel):
    status: str
    db: str
