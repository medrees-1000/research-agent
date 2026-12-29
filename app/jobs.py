"""In-memory job store (lost on restart, and only works with one server process)."""

import asyncio
import logging
import uuid

from app.graph import build_graph
from app.schemas import ErrorDetail, JobResponse, JobStatus

logger = logging.getLogger(__name__)

MAX_RUNNING_JOBS = 2  # the rest wait as "queued"; per server process


class JobStore:
    """In-memory job store with bounded concurrency."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobResponse] = {}
        self._questions: dict[str, str] = {}
        self._semaphore = asyncio.Semaphore(MAX_RUNNING_JOBS)

    def create(self, question: str) -> str:
        """Register a queued job and return its id."""
        job_id = str(uuid.uuid4())
        self._questions[job_id] = question
        self._jobs[job_id] = JobResponse(job_id=job_id, status=JobStatus.QUEUED)
        return job_id

    def get(self, job_id: str) -> JobResponse | None:
        """Return the job, or None if unknown."""
        return self._jobs.get(job_id)

    async def run(self, job_id: str) -> None:
        """Move queued -> running -> done/failed around one graph run. Never raise."""
        if job_id not in self._jobs or job_id not in self._questions:
            logger.warning("Attempted to run unknown job_id=%s", job_id)
            return

        async with self._semaphore:
            current = self._jobs.get(job_id)
            question = self._questions.get(job_id)
            if current is None or question is None:
                logger.warning("Job disappeared before running job_id=%s", job_id)
                return

            self._jobs[job_id] = current.model_copy(
                update={"status": JobStatus.RUNNING, "error": None}
            )
            try:
                state = await build_graph().ainvoke({"question": question})
            except Exception:
                logger.exception("Job failed for job_id=%s", job_id)
                latest = self._jobs.get(job_id)
                if latest is not None:
                    self._jobs[job_id] = latest.model_copy(
                        update={
                            "status": JobStatus.FAILED,
                            "error": ErrorDetail(
                                code="job_failed",
                                message="Research job failed while processing the request.",
                            ),
                        }
                    )
                return

            for finding in state.get("findings") or []:
                error = (
                    finding.get("error")
                    if isinstance(finding, dict)
                    else getattr(finding, "error", None)
                )
                if error is not None and error != "":
                    logger.warning("Finding error in job_id=%s: %s", job_id, error)

            latest = self._jobs.get(job_id)
            if latest is not None:
                self._jobs[job_id] = latest.model_copy(
                    update={
                        "status": JobStatus.DONE,
                        "report": state.get("report"),
                        "error": None,
                    }
                )
