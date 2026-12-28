import asyncio

import pytest

from tools import mcp_client


def test_callers_error_is_not_swallowed():
    async def run():
        async with mcp_client.mcp_tools_session():
            raise ValueError("agent blew up")

    with pytest.raises(ValueError, match="agent blew up"):
        asyncio.run(run())
