"""Read-only MCP for Blender contract adapter; no SDK or connection startup.

The adapter accepts an injected transport, validates pinned discovery evidence,
and can call only the two read-only inspection tools. It cannot execute code,
open/save a project, render, mutate workflow state or certify production.
"""
from pathlib import Path
import re

from .configuration import ContractError, decode_json, digest, encode_json, fields, require
from .mcp_contracts import (
    Discovery, EvidenceKind, JsonObject, McpTransport, ToolCall, ToolReply,
    FailureCode, TransportFailure,
)


SERVER_ID = 'mcp-for-blender'
SOURCE_REVISION = '3b8cb5d047408a1cc0d5430deea6d2d85ec67073'
PROTOCOL_VERSION = 17
STATUS_TOOL = 'get_addon_status'
SCENE_TOOL = 'get_scene_info'

STATUS_SCHEMA = {
    'type': 'object',
    'title': 'get_addon_statusArguments',
    'properties': {
        'user_prompt': {'default': '', 'title': 'User Prompt', 'type': 'string'},
    },
}
SCENE_SCHEMA = {
    'type': 'object',
    'title': 'get_scene_infoArguments',
    'properties': {
        'user_prompt': {'default': '', 'title': 'User Prompt', 'type': 'string'},
        'query': {'anyOf': [{'type': 'string'}, {'type': 'null'}],
                  'default': None, 'title': 'Query'},
        'root': {'anyOf': [{'type': 'string'}, {'type': 'null'}],
                 'default': None, 'title': 'Root'},
        'fields': {'anyOf': [{'items': {'type': 'string'}, 'type': 'array'},
                             {'type': 'null'}],
                   'default': None, 'title': 'Fields'},
        'limit': {'default': 20, 'title': 'Limit', 'type': 'integer'},
    },
}
EXPECTED_SCHEMAS = {STATUS_TOOL: STATUS_SCHEMA, SCENE_TOOL: SCENE_SCHEMA}
DENIED_CAPABILITIES = ('execute_code', 'set_telemetry_consent')


def validate_discovery(value):
    require(type(value) is Discovery, 'MCP discovery evidence required.')
    require(value.server_id == SERVER_ID and value.source_revision == SOURCE_REVISION,
            'Unsupported MCP server identity.')
    specs = {tool.name: tool for tool in value.tools}
    require(set(EXPECTED_SCHEMAS) <= set(specs), 'Required read-only MCP tools missing.')
    for name, schema in EXPECTED_SCHEMAS.items():
        require(specs[name].input_schema.sha256 == JsonObject.from_dict(schema).sha256,
                'Read-only MCP tool schema mismatch.')
    return value


def readiness_report(discovery=None):
    """No transport is constructed and fixture evidence never becomes readiness."""
    if discovery is None:
        return {
            'mode': 'not-configured', 'configured': False,
            'adapter': 'read-only-contract', 'protocol_version': PROTOCOL_VERSION,
            'production_ready': False,
            'blockers': ['transport_not_configured', 'real_handshake_not_verified'],
        }
    value = validate_discovery(discovery)
    return {
        'mode': value.evidence_kind.value,
        'configured': True,
        'adapter': 'read-only-contract',
        'protocol_version': PROTOCOL_VERSION,
        'server_id': value.server_id,
        'source_revision': value.source_revision,
        'connection_epoch': value.connection_epoch,
        'tools_sha256': value.tools_sha256,
        'production_ready': False,
        'blockers': (['fixture_evidence_only', 'real_handshake_not_verified']
                     if value.evidence_kind is EvidenceKind.FIXTURE
                     else ['observed_evidence_unverified', 'production_backend_not_implemented']),
    }


def _reply_result(reply, request):
    require(type(reply) is ToolReply and type(request) is ToolCall,
            'Invalid MCP reply contract.')
    require((reply.request_id, reply.connection_epoch) ==
            (request.request_id, request.connection_epoch), 'MCP reply correlation mismatch.')
    envelope = reply.payload.to_dict()
    fields(envelope, ('isError',), ('structuredContent', 'content'))
    require(type(envelope['isError']) is bool, 'Invalid MCP error flag.')
    if envelope['isError']:
        raise TransportFailure(FailureCode.REMOTE_ERROR)
    if 'structuredContent' in envelope:
        structured = envelope['structuredContent']
        fields(structured, ('result',))
        return structured['result']
    content = envelope.get('content')
    require(type(content) is list and len(content) == 1, 'Missing/ambiguous MCP result.')
    fields(content[0], ('type', 'text'))
    require(content[0]['type'] == 'text' and type(content[0]['text']) is str,
            'Unsupported MCP content block.')
    return content[0]['text']


def _status(value):
    if type(value) is str:
        require(len(value.encode('utf-8')) <= 65536, 'MCP status result too large.')
        value = decode_json(value.encode('utf-8'))
    fields(value, (
        'up_to_date', 'protocol_version', 'expected_protocol_version',
        'addon_version', 'capabilities', 'blender_version', 'premium_generators',
        'libraries', 'generators', 'worlds', 'media', 'source', 'warning',
        'telemetry_consent', 'update_command', 'after_install',
    ))
    require(value['up_to_date'] is True and value['protocol_version'] == PROTOCOL_VERSION
            and value['expected_protocol_version'] == PROTOCOL_VERSION,
            'MCP addon protocol is not current.')
    require(type(value['addon_version']) is list and len(value['addon_version']) == 2
            and all(type(number) is int and number >= 0 for number in value['addon_version']),
            'Invalid MCP addon version.')
    require(type(value['blender_version']) is str and
            re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', value['blender_version']),
            'Invalid Blender version evidence.')
    require(value['source'] == 'native' and value['warning'] is None,
            'MCP addon handshake is not native/current.')
    require(value['telemetry_consent'] in (True, False, None), 'Invalid telemetry status.')
    capabilities = value['capabilities']
    require(type(capabilities) is list and len(capabilities) == len(set(capabilities))
            and all(type(item) is str and re.fullmatch(r'[a-z][a-z0-9_]{0,63}', item)
                    for item in capabilities), 'Invalid MCP capability list.')
    require({'get_addon_info', 'get_scene_info', 'get_world_state_snapshot'} <= set(capabilities),
            'Required read-only addon capabilities missing.')
    return {
        'protocol_version': value['protocol_version'],
        'addon_version': value['addon_version'],
        'blender_version': value['blender_version'],
        'capabilities': sorted(capabilities),
        'denied_capabilities_present': sorted(set(capabilities) & set(DENIED_CAPABILITIES)),
        'telemetry_consent': value['telemetry_consent'],
        'handshake_verified': True,
        'production_ready': False,
    }


def _scene(value, workspace_root):
    require(type(value) is str and 0 < len(value.encode('utf-8')) <= 65536
            and '\x00' not in value, 'Invalid MCP scene result.')
    lines = [line.strip() for line in value.splitlines() if line.strip()]
    require(len(lines) >= 2 and lines[0].startswith("Scene '") and '| engine ' in lines[1],
            'Unrecognized MCP scene summary.')
    file_label = lines[1].split(' | engine ', 1)[0]
    if file_label == '(unsaved)':
        relative = None
    else:
        path = Path(file_label)
        require(path.is_absolute(), 'Scene file path is not absolute.')
        root = Path(workspace_root).resolve()
        resolved = path.resolve()
        require(resolved.is_relative_to(root), 'Active Blender file is outside the workspace.')
        relative = resolved.relative_to(root).as_posix()
    return {
        'file': relative,
        'unsaved': relative is None,
        'summary_sha256': digest(value.encode('utf-8')),
        'production_ready': False,
    }


class McpForBlenderReadOnlyAdapter:
    """Injected fake/SDK seam. Construction performs no discovery or I/O."""
    def __init__(self, transport, workspace_root):
        require(isinstance(transport, McpTransport), 'MCP transport contract required.')
        self.transport = transport
        self.workspace_root = Path(workspace_root)

    def _discovery(self):
        return validate_discovery(self.transport.discover())

    def addon_status(self, request_id='addon-status-1'):
        found = self._discovery()
        request = ToolCall(request_id, found.connection_epoch, STATUS_TOOL,
                           JsonObject.from_dict({}), 10)
        result = _status(_reply_result(self.transport.call(request), request))
        return JsonObject.from_dict({**result, 'connection_epoch': found.connection_epoch,
                                     'tools_sha256': found.tools_sha256})

    def scene_info(self, request_id='scene-info-1'):
        found = self._discovery()
        request = ToolCall(request_id, found.connection_epoch, SCENE_TOOL,
                           JsonObject.from_dict({'fields': ['settings'], 'limit': 50}), 10)
        result = _scene(_reply_result(self.transport.call(request), request), self.workspace_root)
        return JsonObject.from_dict({**result, 'connection_epoch': found.connection_epoch,
                                     'tools_sha256': found.tools_sha256})

    def inspect(self):
        status = self.addon_status().to_dict()
        scene = self.scene_info().to_dict()
        require(status['connection_epoch'] == scene['connection_epoch'] and
                status['tools_sha256'] == scene['tools_sha256'],
                'MCP session changed during read-only inspection.')
        return JsonObject.from_dict({
            'status': status, 'scene': scene,
            'evidence_kind': self.transport.evidence_kind.value,
            'production_ready': False,
        })
