"""FastAPI entry point. /healthz works; the research routes are yours to build."""

import logging

from fastapi import FastAPI, HTTPException

from app import config
from app.schemas import HealthResponse, ResearchRequest

logging.basicConfig(level=config.LOG_LEVEL)

app = FastAPI(title="Research Agent")

# TODO 1: request-logging middleware (route, status, duration, job_id)
# TODO 2: exception handlers: validation errors -> 400 (FastAPI's default is 422),
#         unexpected errors -> structured 500 with no stack trace


@app.get("/healthz", response_model=HealthResponse)
async def healthz() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/research", status_code=202)
async def create_research(request: ResearchRequest):
    # TODO 3: create a job, start the graph in the background, return job_id
    raise HTTPException(status_code=501, detail="Not implemented yet")


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    # TODO 4: return status and result; 404 if unknown
    raise HTTPException(status_code=501, detail="Not implemented yet")
