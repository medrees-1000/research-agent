"""API request and response models.

Syntax you will need:

    class Color(str, Enum):        # a fixed set of values that turns into JSON text
        RED = "red"

    name: str = Field(min_length=1, max_length=10)
    model_config = ConfigDict(str_strip_whitespace=True)   # trim before checking
"""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from agents.schemas import Report

MAX_QUESTION_CHARS = 500


class HealthResponse(BaseModel):
    status: str


class ResearchRequest(BaseModel):
    """TODO 1: reject an empty or whitespace-only question, or one over MAX_QUESTION_CHARS."""
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)


class JobStatus(str, Enum):
    """TODO 2: make this an enum: queued, running, done, failed."""
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class JobCreatedResponse(BaseModel):
    """TODO 3: `job_id` and `status`."""
    job_id: str
    status: JobStatus


class ErrorDetail(BaseModel):
    """TODO 4: `code` (short, e.g. "not_found") and `message` (safe to show a user)."""
    code: str
    message: str


class ErrorResponse(BaseModel):
    """TODO 5: `error`, an ErrorDetail. Every error reply has this shape."""
    error: ErrorDetail


class JobResponse(BaseModel):
    """TODO 6: `job_id`, `status`, `report` (agents.schemas.Report, only when done) and
    `error` (ErrorDetail, only when failed)."""
    job_id: str
    status: JobStatus
    report: Report | None = None
    error: ErrorDetail | None = None
