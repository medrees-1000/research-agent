"""FastAPI entry point. /healthz works; the research routes are yours to build."""

import logging
import time

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config
from app.jobs import JobStore
from app.schemas import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    JobCreatedResponse,
    JobResponse,
    JobStatus,
    ResearchRequest,
)

logging.basicConfig(level=config.LOG_LEVEL)

app = FastAPI(title="Research Agent")
jobs = JobStore()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(
            code="validation_error",
            message="Invalid request payload.",
        )
    )
    return JSONResponse(status_code=400, content=payload.model_dump(mode="json"))


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) and exc.detail else "Request failed."
    payload = ErrorResponse(
        error=ErrorDetail(
            code=f"http_{exc.status_code}",
            message=detail,
        )
    )
    return JSONResponse(status_code=exc.status_code, content=payload.model_dump(mode="json"))


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    payload = ErrorResponse(
        error=ErrorDetail(
            code="internal_error",
            message="An unexpected error occurred.",
        )
    )
    return JSONResponse(status_code=500, content=payload.model_dump(mode="json"))


logger = logging.getLogger(__name__)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """One line per request. Tool errors are logged by the job, under the same job_id."""
    start = time.perf_counter()
    status = 500  # stays 500 if call_next raises: that reply is built outside this function
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        job_id = getattr(request.state, "job_id", None) or request.path_params.get("job_id")
        logger.info(
            "request method=%s route=%s status=%s duration_ms=%.0f job_id=%s",
            request.method,
            route.path if route else request.url.path,
            status,
            (time.perf_counter() - start) * 1000,
            job_id or "-",
        )


@app.get("/healthz", response_model=HealthResponse)
async def healthz() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/research", status_code=202, response_model=JobCreatedResponse)
async def create_research(
    request: ResearchRequest,
    background_tasks: BackgroundTasks,
    http_request: Request,
) -> JobCreatedResponse:
    job_id = jobs.create(request.question)
    http_request.state.job_id = job_id  # for the request log
    background_tasks.add_task(jobs.run, job_id)
    return JobCreatedResponse(job_id=job_id, status=JobStatus.QUEUED)


@app.get("/jobs/{job_id}", response_model=JobResponse)
async def get_research(job_id: str) -> JobResponse:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job
