import asyncio
import json

import pytest

from tools import mcp_server as server

TICKERS = {"0": {"cik_str": 1, "ticker": "ACME", "title": "Acme"}}
SUBMISSIONS = {
    "filings": {
        "recent": {
            "form": ["8-K", "10-K"],
            "accessionNumber": ["0-0", "0000000001-26-000001"],
            "reportDate": ["2026-01-01", "2025-12-31"],
            "filingDate": ["2026-01-02", "2026-02-01"],
            "primaryDocument": ["a.htm", "k.htm"],
        }
    }
}
BODY = "We depend on one supplier. " * 1000
DOCUMENT = f"""
<div>Item 1A. Risk Factors 5</div><div>Item 1B. Unresolved Staff Comments 9</div>
<div><span>Item&#160;1A.</span> Risk Factors</div><p>{BODY}</p>
<div>Item 1B. Unresolved Staff Comments</div>
"""


@pytest.fixture(autouse=True)
def fake_sec(monkeypatch):
    async def get(url):
        if url == server.TICKERS_URL:
            return json.dumps(TICKERS)
        if "submissions" in url:
            return json.dumps(SUBMISSIONS)
        return DOCUMENT

    monkeypatch.setattr(server, "_get", get)


def test_reads_the_real_section_in_chunks():
    accession = "0000000001-26-000001"
    first = asyncio.run(server.get_section("acme", accession, "risk_factors"))
    assert first["total_chunks"] == 2
    assert first["text"].startswith("Item 1A. Risk Factors\nWe depend")


def test_unknown_is_not_found_but_unreadable_is_an_error():
    assert asyncio.run(server.list_filings("NOPE"))["status"] == "not_found"
    with pytest.raises(ValueError):
        asyncio.run(server.get_section("ACME", "0000000001-26-000001", "mdna"))
