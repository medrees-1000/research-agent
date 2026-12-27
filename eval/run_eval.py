"""Run the golden set against a running API and print the pass rate."""

from pathlib import Path

GOLDEN = Path(__file__).with_name("golden_set.yaml")
BASE_URL = "http://localhost:8000"


def run_case(case: dict) -> dict:
    """POST the question, poll the job until done/failed or timeout, return the result."""
    raise NotImplementedError


def score(case: dict, result: dict) -> tuple[bool, list[str]]:
    """Return (passed, reasons): source count first, then subtopic coverage."""
    raise NotImplementedError


def main() -> None:
    """Load GOLDEN, run every case, print each result and the pass rate."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
