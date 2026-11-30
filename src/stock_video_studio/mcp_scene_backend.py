"""Typed MCP Scene backend behind StockVideoStudio service guards.

This adapter deliberately does not use MCP for Blender's broad execute-code
tool.  It targets a small reviewed bridge contract which is not implemented by
the currently connected server.  Construction and identity inspection are
inert; injected transports are required and unsupported discovery fails closed.
"""
from pathlib import Path
import os
from uuid import uuid4

from .blender import binding, check_build
from .configuration import ContractError, decode_json, digest, encode_json, fields, require
from .mcp_contracts import (
    BackendAction, BackendRequest, BlenderBackend, Discovery, EvidenceKind,
    JsonObject, McpTransport, ToolCall, ToolReply, ToolSpec,
)
from .blender_mcp import _reply_result


SERVER_ID = 'stock-video-studio-blender-bridge'
# SHA-1 of the authored contract label, not evidence of a deployed bridge.
from hashlib import sha1
CONTRACT_REVISION = sha1(b'svs-typed-bridge-v002-save-copy').hexdigest()
SAVE_TOOL = 'svs_scene_save_copy'
INSPECT_TOOL = 'svs_scene_inspect'
CONSTRUCT_TOOL = 'svs_scene_construct'
STILL_TOOL = 'svs_preview_still'


IDENTITY_FIELDS = {
    'job_id': {'type': 'string'},
    'attempt_id': {'type': 'string'},
    'binding_sha256': {'type': 'string'},
}
SOURCE_FIELDS = {
    'source': {'type': ['object', 'null']},
    'attempt_root': {'type': 'string'},
    'autoexec': {'const': False},
}
INSPECT_SCHEMA = {
    'type': 'object', 'properties': {**IDENTITY_FIELDS, **SOURCE_FIELDS},
    'required': [*IDENTITY_FIELDS, *SOURCE_FIELDS], 'additionalProperties': False,
}
CONSTRUCT_SCHEMA = {
    'type': 'object',
    'properties': {
        **IDENTITY_FIELDS, **SOURCE_FIELDS,
        'output': {'type': 'string'}, 'adapter': {'type': 'string'},
        'settings': {'type': 'object'}, 'motion': {'type': 'array'},
        'overwrite': {'const': False},
    },
    'required': [*IDENTITY_FIELDS, *SOURCE_FIELDS, 'output', 'adapter',
                 'settings', 'motion', 'overwrite'],
    'additionalProperties': False,
}
STILL_SCHEMA = {
    'type': 'object',
    'properties': {
        **IDENTITY_FIELDS,
        'source': {'type': 'object'}, 'attempt_root': {'type': 'string'},
        'output': {'type': 'string'}, 'frame': {'type': 'integer'},
        'width': {'type': 'integer'}, 'height': {'type': 'integer'},
        'autoexec': {'const': False}, 'overwrite': {'const': False},
    },
    'required': [*IDENTITY_FIELDS, 'source', 'attempt_root', 'output', 'frame',
                 'width', 'height', 'autoexec', 'overwrite'],
    'additionalProperties': False,
}
EXPECTED_SCHEMAS = {
    SAVE_TOOL: {'type': 'object', 'properties': {**IDENTITY_FIELDS, **SOURCE_FIELDS,
                'source': {'type': 'object'}, 'output': {'type': 'string'}, 'overwrite': {'const': False}},
                'required': [*IDENTITY_FIELDS, *SOURCE_FIELDS, 'output', 'overwrite'], 'additionalProperties': False},
    INSPECT_TOOL: INSPECT_SCHEMA,
    CONSTRUCT_TOOL: CONSTRUCT_SCHEMA,
    STILL_TOOL: STILL_SCHEMA,
}
ACTION_TOOL = {
    BackendAction.SAVE: SAVE_TOOL,
    BackendAction.INSPECT: INSPECT_TOOL,
    BackendAction.CONSTRUCT: CONSTRUCT_TOOL,
    BackendAction.STILL: STILL_TOOL,
}


def validate_bridge_discovery(value):
    require(type(value) is Discovery, 'Typed bridge discovery required.')
    require(value.server_id == SERVER_ID and value.source_revision == CONTRACT_REVISION,
            'Unsupported typed Blender bridge identity.')
    tools = {item.name: item for item in value.tools}
    require(set(tools) == set(EXPECTED_SCHEMAS),
            'Typed bridge must expose only the reviewed Scene tools.')
    for name, schema in EXPECTED_SCHEMAS.items():
        require(tools[name].input_schema.sha256 == JsonObject.from_dict(schema).sha256,
                'Typed Blender bridge schema mismatch.')
    return value


def bridge_readiness(discovery=None):
    if discovery is None:
        return {
            'configured': False, 'mode': 'not-configured',
            'required_server': SERVER_ID,
            'current_mcp_for_blender_compatible': False,
            'production_ready': False,
            'blockers': ['typed_bridge_not_configured', 'mutation_transport_unavailable'],
        }
    found = validate_bridge_discovery(discovery)
    return {
        'configured': True, 'mode': found.evidence_kind.value,
        'required_server': SERVER_ID, 'tools_sha256': found.tools_sha256,
        'production_ready': False,
        'blockers': (['fixture_evidence_only', 'real_typed_bridge_unverified']
                     if found.evidence_kind is EvidenceKind.FIXTURE
                     else ['observed_bridge_unaccepted', 'production_acceptance_pending']),
    }


class TypedMcpSceneBackend(BlenderBackend):
    """Concrete typed-tool adapter; it grants no job claim or approval."""
    def __init__(self, transport, workspace, *, request_id_factory=None):
        require(isinstance(transport, McpTransport), 'MCP transport contract required.')
        require(hasattr(workspace, 'root') and callable(getattr(workspace, 'path', None)),
                'Workspace service required.')
        self.transport = transport
        self.workspace = workspace
        self.workspace_root = Path(workspace.root).resolve()
        self._request_id = request_id_factory or (lambda: 'bridge-' + uuid4().hex)

    @property
    def evidence_kind(self):
        return self.transport.evidence_kind

    def _discovery(self):
        return validate_bridge_discovery(self.transport.discover())

    def identity(self):
        found = self._discovery()
        return JsonObject.from_dict({
            'server_id': found.server_id,
            'contract_revision': found.source_revision,
            'connection_epoch': found.connection_epoch,
            'tools_sha256': found.tools_sha256,
            'evidence_kind': found.evidence_kind.value,
            'production_ready': False,
        })

    def _relative(self, value, *, exists=None):
        require(type(value) is str and '\\' not in value and value,
                'Bridge paths must be workspace-relative forward-slash paths.')
        path = self.workspace.path(value)
        resolved = path.resolve()
        for item in (path, *path.parents):
            if item == self.workspace_root.parent:
                break
            if os.path.lexists(item) and (item.is_symlink() or
                    bool(getattr(item.lstat(), 'st_file_attributes', 0) & 0x400)):
                raise ContractError('Linked bridge path rejected.')
        if exists is True:
            require(path.is_file(), 'Bridge source is missing.')
        if exists is False:
            require(not os.path.lexists(path), 'Bridge output already exists.')
        return path

    def _source(self, value):
        if value is None:
            return None
        fields(value, ('path', 'sha256', 'bytes'))
        path = self._relative(value['path'], exists=True)
        require(binding(self.workspace, value['path']) == value,
                'Bridge source binding changed.')
        return path

    def execute(self, request, *, tick=None):
        require(type(request) is BackendRequest, 'Bound backend request required.')
        require(request.action in ACTION_TOOL, 'Unsupported Scene action.')
        found = self._discovery()
        value = request.parameters.to_dict()
        fields(value, ('attempt_root', 'source'),
               ('output', 'adapter', 'settings', 'motion', 'frame', 'width', 'height'))
        root = self._relative(value['attempt_root'])
        require(root.is_dir(), 'Unknown bridge attempt root.')
        source = self._source(value['source'])
        if request.action is BackendAction.SAVE:
            fields(value, ('attempt_root', 'source', 'output'))
            output = self._relative(value['output'], exists=False)
            require(source and source.is_relative_to(root) and output.is_relative_to(root)
                    and source.suffix.lower() == output.suffix.lower() == '.blend', 'Expected attempt-local Blender paths.')
        elif request.action is BackendAction.CONSTRUCT:
            fields(value, ('attempt_root', 'source', 'output', 'adapter', 'settings', 'motion'))
            output = self._relative(value['output'], exists=False)
            require(output.is_relative_to(root), 'Scene output escaped its attempt.')
        elif request.action is BackendAction.STILL:
            fields(value, ('attempt_root', 'source', 'output', 'frame', 'width', 'height'))
            require(source is not None, 'Preview still requires a bound Scene source.')
            output = self._relative(value['output'], exists=False)
            require(output.is_relative_to(root), 'Still output escaped its attempt.')
            require(type(value['frame']) is int and 0 <= value['frame'] <= 1801 and
                    (value['width'], value['height']) in ((320, 180), (3840, 2160)),
                    'Only bounded landscape technical/native Preview stills are enabled.')
        else:
            require('output' not in value, 'Inspection cannot write an output.')
        arguments = {
            'job_id': request.job_id, 'attempt_id': request.attempt_id,
            'binding_sha256': request.binding_sha256,
            'source': value['source'], 'attempt_root': value['attempt_root'],
            'autoexec': False,
        }
        if request.action is BackendAction.SAVE:
            arguments.update(output=value['output'], overwrite=False)
        elif request.action is BackendAction.CONSTRUCT:
            arguments.update(output=value['output'], adapter=value['adapter'],
                             settings=value['settings'], motion=value['motion'], overwrite=False)
        elif request.action is BackendAction.STILL:
            arguments.update(output=value['output'], frame=value['frame'], width=value['width'],
                             height=value['height'], overwrite=False)
        if tick:
            tick()
        call = ToolCall(self._request_id(), found.connection_epoch,
                        ACTION_TOOL[request.action], JsonObject.from_dict(arguments), 60)
        result = _reply_result(self.transport.call(call), call)
        if type(result) is str:
            require(len(result.encode('utf-8')) <= 262144, 'Bridge result too large.')
            result = decode_json(result.encode('utf-8'))
        require(type(result) is dict, 'Malformed typed bridge result.')
        fields(result, ('job_id', 'attempt_id', 'binding_sha256', 'build', 'inventory'),
               ('scene', 'configured', 'image', 'endpoint_transforms'))
        require((result['job_id'], result['attempt_id'], result['binding_sha256']) ==
                (request.job_id, request.attempt_id, request.binding_sha256),
                'Typed bridge result correlation mismatch.')
        check_build(result['build'])
        if request.action is BackendAction.SAVE:
            fields(result, ('job_id', 'attempt_id', 'binding_sha256', 'build', 'inventory', 'scene'))
            require(result['scene'] == binding(self.workspace, value['output'])
                    and binding(self.workspace, value['source']['path']) == value['source'],
                    'Save-copy binding mismatch.')
        if request.action is BackendAction.CONSTRUCT:
            fields(result, ('job_id', 'attempt_id', 'binding_sha256', 'build', 'inventory',
                            'scene', 'configured'))
            require(result['scene'] == binding(self.workspace, value['output']),
                    'Saved Scene binding mismatch.')
        elif request.action is BackendAction.STILL:
            fields(result, ('job_id', 'attempt_id', 'binding_sha256', 'build', 'inventory',
                            'image', 'endpoint_transforms'))
            image = result['image']
            fields(image, ('path', 'sha256', 'bytes', 'width', 'height'))
            expected = binding(self.workspace, value['output'])
            require({k: image[k] for k in ('path', 'sha256', 'bytes')} == expected and
                    (image['width'], image['height']) == (value['width'], value['height']),
                    'Preview still binding/dimensions mismatch.')
        if tick:
            tick()
        return JsonObject.from_dict(result)
