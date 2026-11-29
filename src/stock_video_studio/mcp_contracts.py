"""Offline MCP/backend value contracts. No SDK, connections, processes or I/O.

These are internal application interfaces, not MCP wire envelopes. Actual SDK
discovery/parsing, guards and production backends are separate future work.
"""
from dataclasses import dataclass, field
from enum import Enum
import math
import re
from typing import Callable, Protocol, runtime_checkable
from uuid import UUID

from .configuration import ContractError, decode_json, digest, encode_json, require


MAX_JSON_BYTES = 262144


def _name(value):
    require(type(value) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', value),
            'Invalid MCP contract identifier.')


def _hash(value):
    require(type(value) is str and re.fullmatch(r'[0-9a-f]{64}', value), 'Invalid evidence digest.')


def _json(value, depth=0):
    require(depth <= 32, 'JSON nesting limit exceeded.')
    if type(value) is dict:
        require(len(value) <= 4096 and all(type(k) is str for k in value), 'Invalid JSON object.')
        for item in value.values():
            _json(item, depth + 1)
    elif type(value) is list:
        require(len(value) <= 4096, 'JSON collection limit exceeded.')
        for item in value:
            _json(item, depth + 1)
    else:
        require(value is None or type(value) in (str, bool, int, float), 'Unsupported JSON value.')
        if type(value) is float:
            require(math.isfinite(value), 'Nonfinite JSON number.')


@dataclass(frozen=True, slots=True)
class JsonObject:
    """Immutable bounded JSON snapshot; repr never includes the payload."""
    raw: bytes = field(repr=False)

    def __post_init__(self):
        require(type(self.raw) is bytes and len(self.raw) <= MAX_JSON_BYTES, 'Invalid JSON byte budget.')
        try:
            value = decode_json(self.raw)
            require(type(value) is dict, 'Expected JSON object.')
            _json(value)
            raw = encode_json(value)
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise ContractError('Invalid bounded JSON object.') from None
        require(len(raw) <= MAX_JSON_BYTES, 'JSON byte budget exceeded.')
        object.__setattr__(self, 'raw', raw)

    @classmethod
    def from_dict(cls, value):
        require(type(value) is dict, 'Expected JSON object.')
        try:
            _json(value)
            raw = encode_json(value)
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise ContractError('Invalid bounded JSON object.') from None
        return cls(raw)

    def to_dict(self):
        return decode_json(self.raw)

    @property
    def sha256(self):
        return digest(self.raw)


class EvidenceKind(str, Enum):
    FIXTURE = 'fixture-only'
    OBSERVED = 'observed-unverified'


@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    input_schema: JsonObject

    def __post_init__(self):
        _name(self.name)
        require(type(self.input_schema) is JsonObject, 'Expected immutable input schema.')
        require(self.input_schema.to_dict().get('type') == 'object', 'Expected object input schema.')


@dataclass(frozen=True, slots=True)
class Discovery:
    """Discovery evidence alone can never grant production readiness."""
    server_id: str
    source_revision: str
    connection_epoch: str
    tools: tuple[ToolSpec, ...]
    evidence_kind: EvidenceKind

    def __post_init__(self):
        _name(self.server_id)
        _name(self.connection_epoch)
        require(type(self.source_revision) is str and re.fullmatch(r'[0-9a-f]{40}', self.source_revision),
                'Invalid source revision.')
        require(type(self.evidence_kind) is EvidenceKind, 'Invalid discovery evidence kind.')
        require(type(self.tools) is tuple and len(self.tools) <= 256, 'Invalid immutable tool list.')
        require(all(type(t) is ToolSpec for t in self.tools), 'Invalid tool specification.')
        require(len({t.name for t in self.tools}) == len(self.tools), 'Duplicate tool names.')

    @property
    def tools_sha256(self):
        return JsonObject.from_dict({'tools': [
            {'name': t.name, 'input_schema_sha256': t.input_schema.sha256}
            for t in sorted(self.tools, key=lambda t: t.name)]}).sha256

    @property
    def production_ready(self):
        return False


@dataclass(frozen=True, slots=True)
class ToolCall:
    request_id: str
    connection_epoch: str
    tool: str
    arguments: JsonObject = field(repr=False)
    timeout_seconds: float

    def __post_init__(self):
        for value in (self.request_id, self.connection_epoch, self.tool):
            _name(value)
        require(type(self.arguments) is JsonObject, 'Expected immutable arguments.')
        require(type(self.timeout_seconds) in (int, float) and 0 < self.timeout_seconds <= 86400
                and math.isfinite(self.timeout_seconds), 'Invalid call deadline budget.')


@dataclass(frozen=True, slots=True)
class ToolReply:
    """Raw SDK result snapshot; not parsed success or verified artifact evidence."""
    request_id: str
    connection_epoch: str
    payload: JsonObject = field(repr=False)

    def __post_init__(self):
        _name(self.request_id)
        _name(self.connection_epoch)
        require(type(self.payload) is JsonObject, 'Expected immutable reply payload.')


class ExecutionState(str, Enum):
    NOT_STARTED = 'not-started'
    STARTED = 'started'
    UNKNOWN = 'unknown'


class FailureCode(str, Enum):
    UNAVAILABLE = 'unavailable'
    QUEUE_TIMEOUT = 'queue-timeout'
    RESPONSE_TIMEOUT = 'response-timeout'
    DISCONNECTED = 'disconnected'
    PROTOCOL = 'protocol-error'
    DENIED = 'permission-denied'
    SESSION_CHANGED = 'session-changed'
    REMOTE_ERROR = 'remote-error'


class TransportFailure(ContractError):
    """Safe classification only: no remote messages, arguments or credentials.

    Execution state is explicit evidence, never inferred from retryability/code.
    A caller must reconcile started/unknown operations, not replay them blindly.
    """
    def __init__(self, code, execution_state=ExecutionState.UNKNOWN):
        require(type(code) is FailureCode and type(execution_state) is ExecutionState,
                'Invalid transport failure classification.')
        self.code = code
        self.execution_state = execution_state
        super().__init__('MCP transport failure: ' + code.value + ' (' + execution_state.value + ').')

    @property
    def requires_reconciliation(self):
        return self.execution_state is not ExecutionState.NOT_STARTED


@dataclass(frozen=True, slots=True)
class CancelReceipt:
    request_id: str
    connection_epoch: str
    accepted: bool

    def __post_init__(self):
        _name(self.request_id)
        _name(self.connection_epoch)
        require(type(self.accepted) is bool, 'Invalid cancellation acknowledgement.')

    @property
    def execution_stopped(self):
        # Acknowledging a request is not evidence that native Blender stopped.
        return False


@runtime_checkable
class McpTransport(Protocol):
    """Future SDK facade; construction must be inert, with no implicit startup.

    request_id/epoch are local correlation keys, not assumed upstream fields.
    Failure must report uncertainty, never replay mutations or fall back to CLI.
    cancel() acknowledges a request only; it cannot certify process termination.
    """
    @property
    def evidence_kind(self) -> EvidenceKind: ...

    def discover(self) -> Discovery: ...

    def call(self, request: ToolCall) -> ToolReply: ...

    def cancel(self, request_id: str) -> CancelReceipt: ...


class BackendAction(str, Enum):
    INSPECT = 'inspect'
    CONSTRUCT = 'construct'
    SAVE = 'save'
    STILL = 'still'
    RENDER_FRAME = 'render-frame'


@dataclass(frozen=True, slots=True)
class BackendRequest:
    job_id: str
    attempt_id: str
    action: BackendAction
    binding_sha256: str
    parameters: JsonObject = field(repr=False)

    def __post_init__(self):
        for value in (self.job_id, self.attempt_id):
            try:
                require(type(value) is str and str(UUID(value)) == value, 'Invalid canonical job/attempt UUID.')
            except ValueError:
                raise ContractError('Invalid canonical job/attempt UUID.') from None
        require(type(self.action) is BackendAction, 'Invalid backend action.')
        _hash(self.binding_sha256)
        require(type(self.parameters) is JsonObject, 'Expected immutable backend parameters.')


@runtime_checkable
class BlenderBackend(Protocol):
    """Proposed seam only. No concrete backend or approval bypass is provided.

    Services must verify gates/claims/paths/bindings before execute, and register
    and validate artifacts afterwards. A binding digest is not an approval.
    Native-render cancellation must not inherit the historical PID/kill model.
    """
    @property
    def evidence_kind(self) -> EvidenceKind: ...

    def identity(self) -> JsonObject: ...

    def execute(self, request: BackendRequest, *, tick: Callable[[], None] | None = None) -> JsonObject: ...
