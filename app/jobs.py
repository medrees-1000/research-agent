"""In-memory job store (lost on restart: note that in your tradeoffs)."""


class JobStore:
    def create(self, question: str) -> str:
        """Register a queued job and return its id."""
        raise NotImplementedError

    def get(self, job_id: str):
        """Return the job record, or None if unknown."""
        raise NotImplementedError

    async def run(self, job_id: str) -> None:
        """Move queued -> running -> done/failed around one graph run. Never raise."""
        raise NotImplementedError
