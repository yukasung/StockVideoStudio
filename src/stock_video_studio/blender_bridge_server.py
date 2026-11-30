"""Exact-schema MCP stdio server for the project-local Blender bridge.

Importing this module starts no process, socket, server, or Blender operation.
"""
import asyncio

from .blender_bridge_client import BlenderBridgeClient
from .configuration import ContractError
from .mcp_scene_backend import (
    CONSTRUCT_TOOL, EXPECTED_SCHEMAS, INSPECT_TOOL, SERVER_ID, STILL_TOOL, SAVE_TOOL,
)


SERVER_VERSION = '0.1.4'
TOOL_OPERATION = {
    SAVE_TOOL: 'save_copy',
    INSPECT_TOOL: 'inspect',
    CONSTRUCT_TOOL: 'construct',
    STILL_TOOL: 'still',
}


def _client_from_environment():
    return BlenderBridgeClient()


def create_server(client=None):
    """Create an MCP server. An injected client keeps protocol tests offline."""
    from mcp.server.lowlevel import Server
    from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool

    # Keep initialization/discovery inert. Private session configuration is
    # required only when an actual typed tool call is made.
    bridge = client

    async def list_tools(context, params):
        return ListToolsResult(tools=[
            Tool(name=name, description='Reviewed typed StockVideoStudio Blender operation.',
                 inputSchema=schema)
            for name, schema in EXPECTED_SCHEMAS.items()
        ])

    async def call_tool(context, params):
        operation = TOOL_OPERATION.get(params.name)
        if operation is None or type(params.arguments) is not dict:
            return CallToolResult(isError=True,
                content=[TextContent(type='text', text='Denied typed bridge request.')])
        try:
            active = bridge or _client_from_environment()
            result = await asyncio.to_thread(active.call, operation, params.arguments)
            return CallToolResult(isError=False, structuredContent={'result': result},
                                  content=[])
        except (ContractError, ValueError, TypeError, OSError):
            return CallToolResult(isError=True,
                content=[TextContent(type='text', text='Typed bridge operation failed.')])

    return Server(SERVER_ID, version=SERVER_VERSION,
                  on_list_tools=list_tools, on_call_tool=call_tool,
                  get_tool_input_schema=lambda name: EXPECTED_SCHEMAS.get(name))


async def _run():
    from mcp.server.stdio import stdio_server
    server = create_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream,
                         server.create_initialization_options())


def main():
    asyncio.run(_run())


if __name__ == '__main__':
    main()
