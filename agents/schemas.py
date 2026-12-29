"""Structured data passed between agents.

Fill in the fields. Invalid data raises pydantic.ValidationError.
Syntax you will need:

    name: str                                  # required
    error: str | None = None                   # optional
    status: Literal["a", "b"]                  # only these values
    items: list[str] = Field(default_factory=list, max_length=4)
"""

from typing import Literal 
from pydantic import BaseModel, Field, StrictInt


class SubTask(BaseModel):
    """One job for one research agent run. Made by the Planner.

    TODO 1: `id` and `question`, both required text.
    TODO 1b: `company` (ticker, text), period ("latest", "previous", or fiscal year int) and
             `section`, one of "risk_factors", "mdna". All required.
    """
    id: str
    question: str
    company: str
    period: Literal["latest", "previous"] | StrictInt
    section: Literal["risk_factors", "mdna"]


class Plan(BaseModel):
    """The Planner's whole output.

    TODO 2: `sub_tasks`, a list of SubTask. May be empty, never more than 4.
    """
    sub_tasks: list[SubTask] = Field(default_factory=list, max_length=4)


class Source(BaseModel):
    """One piece of a filing that a claim can cite.

    TODO 3: `id`, `accession_number`, `section`, `url`, `snippet`.
            The id must identify both the filing and the section.
    """
    id: str
    accession_number: str
    section: str
    url: str
    snippet: str
    
class Finding(BaseModel):
    """What one research agent run produced. A failure is a Finding, not an exception.

    TODO 4: `sub_task_id` (required).
    TODO 5: `status` (required), one of "ok", "failed", "not_found".
    TODO 6: `summary` (empty by default), `source_ids` (empty list by default),
            `error` (None by default; the reason when something went wrong).
    """
    sub_task_id: str
    status: Literal["ok", "failed", "not_found"]
    summary: str = ""
    source_ids: list[str] = Field(default_factory=list)
    error: str | None = None 
    company: str | None = None 
    period: Literal["latest", "previous"] | int | None = None
    section: str | None = None 

class Claim(BaseModel):
    """One statement in the report.

    TODO 7: `text`, and `source_ids` with at least one id (min_length).
    """
    text: str
    source_ids: list[str] = Field(min_length=1)

class Report(BaseModel):
    """The final answer.

    TODO 8: `claims` (list of Claim), `missing` (list of text), and
            `message` (empty by default; used for the fixed no-sources reply).
    """
    claims: list[Claim]
    missing: list[str]
    message: str = ""