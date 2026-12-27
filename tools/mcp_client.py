"""Load tools over the MCP protocol."""


async def load_tools() -> list:
    """Return LangChain tools served by tools/mcp_server.py, or [] if it is unavailable.

    TODO 1: MultiServerMCPClient with a "stdio" connection:
            command=sys.executable, args=["-m", "tools.mcp_server"]
    TODO 2: await client.get_tools()
    TODO 3: catch and log startup/transport errors
    Note: the subprocess gets only part of your environment. Pass `env` if a tool needs a key.
    """
    raise NotImplementedError
