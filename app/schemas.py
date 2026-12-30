"""API request and response models."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from agents.schemas import Report

MAX_QUESTION_CHARS = 500


class HealthResponse(BaseModel):
    status: str


class ResearchRequest(BaseModel):
    """An empty or whitespace-only question, or a very long one, is rejected."""
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)


class JobStatus(str, Enum):
    """Where a job is."""
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class JobCreatedResponse(BaseModel):
    """Reply to POST /research."""
    job_id: str
    status: JobStatus


class ErrorDetail(BaseModel):
    """A short code and a message that is safe to show a user."""
    code: str
    message: str


class ErrorResponse(BaseModel):
    """Every error reply has this shape."""
    error: ErrorDetail


class JobResponse(BaseModel):
    """A job. `report` is set when done, `error` when failed."""
    job_id: str
    status: JobStatus
    report: Report | None = None
    error: ErrorDetail | None = None
