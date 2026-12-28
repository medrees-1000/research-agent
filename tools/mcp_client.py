"""Load tools over the MCP protocol."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging
import os
import sys

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

from app import config

logger = logging.getLogger(__name__)


@asynccontextmanager
async def mcp_tools_session() -> AsyncIterator[list]:
    """Open one stdio MCP session for tools/mcp_server.py and yield LangChain tools."""
    env = {
        k: v
        for k, v in os.environ.items()
        if k in {"PATH", "PYTHONPATH", "SYSTEMROOT", "USERPROFILE", "HOME", "VIRTUAL_ENV"}
    }
    if config.SEC_USER_AGENT:
        env["SEC_USER_AGENT"] = config.SEC_USER_AGENT

    client = MultiServerMCPClient(
        {
            "sec-edgar": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-m", "tools.mcp_server"],
                "env": env,
            }
        }
    )

    started = False
    caller_error = None
    try:
        async with client.session("sec-edgar") as session:
            tools = await load_mcp_tools(session)
            started = True
            try:
                yield tools
            except Exception as error:
                caller_error = error
                raise
    except Exception:
        if caller_error:  # the session wraps it in an ExceptionGroup; hand back the original
            raise caller_error
        if started:  # can't yield a second time
            raise
        logger.exception("Failed to start or load tools from SEC EDGAR MCP server")
        yield []
