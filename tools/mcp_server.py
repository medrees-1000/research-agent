"""Custom stdio MCP server. Run: uv run python -m tools.mcp_server

Never print to stdout here: it carries the protocol.
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("research-tools")


@mcp.tool()
async def search_sources(query: str, max_results: int = 5) -> list[dict]:
    """Search for sources. Returns [{title, url, snippet}].

    TODO: pick a search backend that fits your domain.
    """
    raise NotImplementedError


@mcp.tool()
async def fetch_source(url: str) -> str:
    """Fetch a page and return its text, truncated.

    TODO: timeout, size limit, http(s) only, refuse private network addresses.
    """
    raise NotImplementedError


if __name__ == "__main__":
    mcp.run()
