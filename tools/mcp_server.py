"""Custom stdio MCP server for SEC EDGAR. Run: uv run python -m tools.mcp_server

Never print to stdout here: it carries the protocol.

Problem reporting: "SEC has no such thing" is a normal result with status
"not_found"; anything broken (network, parsing) raises, which MCP reports as an error.
"""

import asyncio
import json
import re
import time
from html.parser import HTMLParser
from typing import Literal

import httpx
from mcp.server.fastmcp import FastMCP

from app import config

mcp = FastMCP("sec-edgar")

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
DOCUMENT_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{document}"

CHUNK_CHARS = 20_000
MIN_SECTION_CHARS = 500  # anything shorter is a table-of-contents line, not a section
# shortcut: spacing is per process; share a limiter if several server processes run at once
MIN_REQUEST_GAP = 0.15  # seconds; SEC allows 10 requests per second

# section -> (heading that starts it, headings that can end it)
SECTIONS = {
    "risk_factors": (r"1a", r"1b|1c|2"),
    "mdna": (r"7", r"7a|8"),
}

_lock = asyncio.Lock()
_last_request = 0.0
_documents: dict[str, str] = {}  # url -> text, so later chunks don't download again


async def _get(url: str) -> str:
    """GET from SEC with the required User-Agent, spaced to respect the rate limit."""
    global _last_request
    if not config.SEC_USER_AGENT:
        raise RuntimeError("SEC_USER_AGENT is not set (see .env.example)")
    async with _lock:
        await asyncio.sleep(max(0.0, _last_request + MIN_REQUEST_GAP - time.monotonic()))
        _last_request = time.monotonic()
    headers = {"User-Agent": config.SEC_USER_AGENT}
    async with httpx.AsyncClient(headers=headers, timeout=20, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text


class _Text(HTMLParser):
    """HTML -> plain text, one line per block so headings sit at the start of a line."""

    BLOCKS = {"p", "div", "tr", "br", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6"}
    HIDDEN = {"script", "style", "ix:header"}  # ix:header holds invisible XBRL data

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.HIDDEN:
            self.hidden += 1
        elif tag in self.BLOCKS:
            self.parts.append("\n")
        elif tag == "td":
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in self.HIDDEN:
            self.hidden -= 1
        elif tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html)
    lines = (" ".join(line.split()) for line in "".join(parser.parts).split("\n"))
    return "\n".join(line for line in lines if line)


def _extract_section(text: str, section: str) -> str:
    """Return the longest span from the start heading to the next end heading.

    Longest, because the table of contents has the same headings with almost nothing between.
    """
    start, end = SECTIONS[section]
    flags = re.IGNORECASE | re.MULTILINE
    ends = [m.start() for m in re.finditer(rf"^item ?(?:{end})\b", text, flags)]
    best = ""
    for match in re.finditer(rf"^item ?{start}\b", text, flags):
        stop = next((e for e in ends if e > match.start()), None)
        if stop and stop - match.start() > len(best):
            best = text[match.start() : stop]
    if len(best) < MIN_SECTION_CHARS:
        raise ValueError(f"Could not locate section {section!r} in this filing")
    return best.strip()


async def _filings(company: str) -> list[dict]:
    """10-K filings for a ticker, newest first. Empty if the ticker is unknown."""
    tickers = json.loads(await _get(TICKERS_URL))
    wanted = company.strip().upper()
    cik = next((r["cik_str"] for r in tickers.values() if r["ticker"] == wanted), None)
    if cik is None:
        return []
    # shortcut: only the "recent" block (about 1000 filings); read "files" too for old years
    recent = json.loads(await _get(SUBMISSIONS_URL.format(cik=cik)))["filings"]["recent"]
    rows = zip(
        recent["form"],
        recent["accessionNumber"],
        recent["reportDate"],
        recent["filingDate"],
        recent["primaryDocument"],
    )
    return [
        {
            "accession_number": accession,
            # shortcut: year the period ended; off by one for years ending in early January
            "fiscal_year": int(period_end[:4]),
            "period_end": period_end,
            "filed": filed,
            "url": DOCUMENT_URL.format(
                cik=cik, folder=accession.replace("-", ""), document=document
            ),
        }
        for form, accession, period_end, filed, document in rows
        if form == "10-K"
    ]


@mcp.tool()
async def list_filings(company: str) -> dict:
    """List a US public company's annual reports (10-K), newest first.

    `company` is the stock ticker, e.g. "AAPL". The first entry is the latest
    filing and the second is the previous one.
    """
    filings = await _filings(company)
    return {"status": "ok" if filings else "not_found", "filings": filings}


@mcp.tool()
async def get_section(
    company: str,
    accession_number: str,
    section: Literal["risk_factors", "mdna"],
    chunk: int = 0,
) -> dict:
    """Read one section of a 10-K, one chunk at a time.

    Get `accession_number` from list_filings. Start at chunk 0 and keep going
    while chunk < total_chunks - 1; otherwise you have only seen part of the section.
    """
    filing = next(
        (f for f in await _filings(company) if f["accession_number"] == accession_number),
        None,
    )
    if filing is None:
        return {"status": "not_found"}
    url = filing["url"]
    if url not in _documents:
        _documents[url] = _to_text(await _get(url))
    body = _extract_section(_documents[url], section)
    total = -(-len(body) // CHUNK_CHARS)  # round up
    if not 0 <= chunk < total:
        return {"status": "not_found", "total_chunks": total}
    return {
        "status": "ok",
        "accession_number": accession_number,
        "section": section,
        "url": url,
        "chunk": chunk,
        "total_chunks": total,
        "text": body[chunk * CHUNK_CHARS : (chunk + 1) * CHUNK_CHARS],
    }


if __name__ == "__main__":
    mcp.run()
