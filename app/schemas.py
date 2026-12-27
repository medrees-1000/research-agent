"""API request and response models."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class ResearchRequest(BaseModel):
    question: str
    # TODO: reject empty or whitespace-only questions; consider a max length


# TODO: JobCreatedResponse, JobStatus enum (queued/running/done/failed),
#       JobResponse, ErrorResponse
