"""Structured data passed between agents."""

from pydantic import BaseModel


class SubTask(BaseModel):
    """TODO: id, question, and anything the researcher needs."""


class Plan(BaseModel):
    """TODO: list of SubTask (may be empty)."""


class Source(BaseModel):
    """TODO: stable id, url, title, snippet."""


class Finding(BaseModel):
    """TODO: sub-task id, summary, source ids, error if it failed."""


class Report(BaseModel):
    """TODO: sections, citations by source id, missing information."""
