"""Researcher: execute one sub-task using MCP tools."""


async def researcher_node(state: dict) -> dict:
    """Return findings and sources for one sub-task. Never raise on tool failure.

    TODO 1: get tools from tools.mcp_client.load_tools()
    TODO 2: let the model call them, with a cap on tool calls
    TODO 3: give every source a stable id
    TODO 4: on error, log it and return a Finding marked as failed
    """
    raise NotImplementedError
