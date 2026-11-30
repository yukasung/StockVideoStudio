"""Explicit MCP SDK transport for one bounded, read-only Blender inspection.

Importing and constructing this module performs no I/O. ``capture()`` is the
only startup boundary: it launches the reviewed stdio MCP server, discovers
tools, validates the pinned schemas, calls two allowlisted read-only tools in
the same session, and closes the server before returning immutable evidence.
"""
import asyncio
from dataclasses import dataclass
import os
from pathlib import Path
from uuid import uuid4

from .blender_mcp import (
    McpForBlenderReadOnlyAdapter, SCENE_TOOL, SERVER_ID, SOURCE_REVISION,
    STATUS_TOOL, validate_discovery,
)
from .configuration import ContractError, require
from .mcp_contracts import (
    CancelReceipt, Discovery, EvidenceKind, ExecutionState, FailureCode,
    JsonObject, McpTransport, ToolCall, ToolReply, ToolSpec, TransportFailure,
)


SERVER_PACKAGE = 'mcp-for-blender@2.4.0'
SERVER_VERSION = '2.4.0'
INITIALIZE_NAME = 'MCP for Blender'
INITIALIZE_VERSION = '1.30.0'
ALLOWED_TOOLS = (STATUS_TOOL, SCENE_TOOL)


def _safe_failure(code, state=ExecutionState.NOT_STARTED):
    return TransportFailure(code, state)


def _reply_payload(result):
    """Keep only the bounded CallToolResult envelope used by the adapter."""
    try:
        value = result.model_dump(by_alias=True, exclude_none=True)
        payload = {'isError': bool(value.get('isError', value.get('is_error', False)))}
        structured = value.get('structuredContent', value.get('structured_content'))
        if structured is not None:
            payload['structuredContent'] = structured
        else:
            payload['content'] = value.get('content', [])
        return JsonObject.from_dict(payload)
    except (AttributeError, TypeError, ValueError, ContractError):
        raise _safe_failure(FailureCode.PROTOCOL, ExecutionState.UNKNOWN) from None


@dataclass(frozen=True, slots=True)
class StdioConfig:
    command: str = 'uvx'
    package: str = SERVER_PACKAGE
    startup_timeout_seconds: float = 20
    call_timeout_seconds: float = 10

    def __post_init__(self):
        require(self.command == 'uvx' and self.package == SERVER_PACKAGE,
                'Only the reviewed MCP server command/version is allowed.')
        for value in (self.startup_timeout_seconds, self.call_timeout_seconds):
            require(type(value) in (int, float) and 0 < value <= 60,
                    'Invalid MCP timeout.')


class CapturedReadOnlyTransport(McpTransport):
    """Immutable observed session capture; it never starts a process itself."""
    def __init__(self, discovery, replies):
        self._discovery = validate_discovery(discovery)
        self._replies = dict(replies)

    @property
    def evidence_kind(self):
        return EvidenceKind.OBSERVED

    def discover(self):
        return self._discovery

    def call(self, request):
        require(type(request) is ToolCall, 'Invalid MCP request.')
        if request.connection_epoch != self._discovery.connection_epoch:
            raise _safe_failure(FailureCode.SESSION_CHANGED)
        key = (request.tool, request.arguments.sha256)
        reply = self._replies.get(key)
        if reply is None:
            raise _safe_failure(FailureCode.DENIED)
        return ToolReply(request.request_id, request.connection_epoch, reply)

    def cancel(self, request_id):
        return CancelReceipt(request_id, self._discovery.connection_epoch, False)


class McpSdkReadOnlyTransport:
    """SDK lifecycle owner. Construction is inert; capture is explicit."""
    def __init__(self, config=None):
        self.config = config or StdioConfig()

    def capture(self, workspace_root=None):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            root = Path(workspace_root or Path.cwd()).resolve()
            return asyncio.run(self._capture(root))
        raise ContractError('Synchronous MCP capture cannot run inside an active event loop.')

    async def _capture(self, workspace_root):
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
            from mcp.types import PaginatedRequestParams
        except (ImportError, ModuleNotFoundError):
            raise _safe_failure(FailureCode.UNAVAILABLE) from None

        config = self.config
        params = StdioServerParameters(
            command=config.command,
            args=[config.package],
            cwd=str(workspace_root),
            env={'PATH': os.environ.get('PATH', ''), 'PYTHONUTF8': '1'},
            encoding='utf-8',
            encoding_error_handler='strict',
        )
        epoch = 'sdk-' + uuid4().hex
        replies = {}
        try:
            with open(os.devnull, 'w', encoding='utf-8') as errlog:
                async with asyncio.timeout(config.startup_timeout_seconds):
                    async with stdio_client(params, errlog=errlog) as streams:
                        async with ClientSession(*streams, read_timeout_seconds=config.call_timeout_seconds) as session:
                            initialized = await session.initialize()
                            info = initialized.server_info
                            require(info.name == INITIALIZE_NAME and info.version == INITIALIZE_VERSION,
                                    'Unsupported MCP server identity/version.')
                            tools = []
                            cursor = None
                            while True:
                                page = await session.list_tools(
                                    params=PaginatedRequestParams(cursor=cursor) if cursor else None)
                                tools.extend(page.tools)
                                cursor = page.next_cursor
                                if not cursor:
                                    break
                            discovery = Discovery(
                                SERVER_ID, SOURCE_REVISION, epoch,
                                tuple(ToolSpec(tool.name, JsonObject.from_dict(tool.input_schema))
                                      for tool in tools),
                                EvidenceKind.OBSERVED,
                            )
                            validate_discovery(discovery)
                            calls = (
                                (STATUS_TOOL, {}),
                                (SCENE_TOOL, {'fields': ['settings'], 'limit': 50}),
                            )
                            for name, arguments in calls:
                                async with asyncio.timeout(config.call_timeout_seconds):
                                    result = await session.call_tool(
                                        name, arguments, read_timeout_seconds=config.call_timeout_seconds)
                                args = JsonObject.from_dict(arguments)
                                replies[(name, args.sha256)] = _reply_payload(result)
            return CapturedReadOnlyTransport(discovery, replies)
        except TransportFailure:
            raise
        except TimeoutError:
            raise _safe_failure(FailureCode.RESPONSE_TIMEOUT, ExecutionState.UNKNOWN) from None
        except ContractError:
            raise
        except (OSError, EOFError, ConnectionError):
            raise _safe_failure(FailureCode.UNAVAILABLE) from None
        except Exception:
            # Do not echo SDK/server exception text: it can contain arguments or paths.
            raise _safe_failure(FailureCode.PROTOCOL, ExecutionState.UNKNOWN) from None

    def inspect(self, workspace_root):
        captured = self.capture(workspace_root)
        return McpForBlenderReadOnlyAdapter(captured, workspace_root).inspect()
