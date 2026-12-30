"""Structured data passed between agents. Invalid data raises pydantic.ValidationError."""

from typing import Literal 
from pydantic import BaseModel, Field, StrictInt


class SubTask(BaseModel):
    """One job for one research agent run. Made by the Planner."""
    id: str
    question: str
    company: str
    period: Literal["latest", "previous"] | StrictInt
    section: Literal["risk_factors", "mdna"]


class Plan(BaseModel):
    """The Planner's whole output. May be empty."""
    sub_tasks: list[SubTask] = Field(default_factory=list, max_length=4)


class Source(BaseModel):
    """One chunk of a filing that a claim can cite. `id` is accession:section:chunk."""
    id: str
    accession_number: str
    section: str
    url: str
    snippet: str
    
class Finding(BaseModel):
    """What one research agent run produced. A failure is a Finding, not an exception."""
    sub_task_id: str
    status: Literal["ok", "failed", "not_found"]
    summary: str = ""
    source_ids: list[str] = Field(default_factory=list)
    error: str | None = None 
    company: str | None = None 
    period: Literal["latest", "previous"] | int | None = None
    section: str | None = None 

class Claim(BaseModel):
    """One statement in the report. It must cite at least one source."""
    text: str
    source_ids: list[str] = Field(min_length=1)

class Report(BaseModel):
    """The final answer. `message` says what could not be read or answered."""
    claims: list[Claim]
    missing: list[str]
    message: str = ""