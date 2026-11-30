"""Compatibility runner that routes existing guarded Scene services to MCP.

It preserves the existing runner report contract while delegating only typed
inspect/construct/still requests to a BlenderBackend.  No Blender executable,
subprocess, execute-code tool, final frame render or automatic retry exists.
"""
from pathlib import Path
from uuid import uuid4

from .blender import binding, check_build
from .configuration import decode_json, digest, encode_json, fields, require
from .mcp_contracts import BackendAction, BackendRequest, BlenderBackend, JsonObject


class McpSceneRunner:
    def __init__(self, workspace, backend):
        require(isinstance(backend, BlenderBackend), 'Typed Blender backend required.')
        self.ws = workspace
        self.backend = backend
        self._context = None

    def identity(self):
        value = self.backend.identity().to_dict()
        return {'transport': 'mcp-typed-scene-v001', 'backend': value}

    def begin_job(self, job_id, attempt_id, binding_sha256):
        require(self._context is None, 'MCP Scene runner is already bound.')
        # BackendRequest performs canonical UUID/hash validation.
        BackendRequest(job_id, attempt_id, BackendAction.INSPECT,
                       binding_sha256, JsonObject.from_dict({}))
        self._context = (job_id, attempt_id, binding_sha256)

    def end_job(self):
        self._context = None

    def _ids(self, request):
        if self._context is not None:
            return self._context
        # Intake/probe operations have no workflow row; bind the exact request.
        return (str(uuid4()), str(uuid4()), digest(encode_json(request)))

    def _relative(self, value):
        path = Path(value)
        require(path.is_absolute(), 'MCP runner paths must be absolute service paths.')
        resolved = path.resolve()
        require(resolved.is_relative_to(self.ws.root), 'MCP runner path escaped workspace.')
        return resolved.relative_to(self.ws.root).as_posix()

    def _source(self, request):
        return binding(self.ws, self._relative(request['source'])) if request.get('source') else None

    def run(self, request, *, timeout=30, tick=None):
        require(type(request) is dict and request.get('action') in ('probe', 'inspect', 'build', 'smoke'),
                'Unsupported typed MCP runner action.')
        require(type(timeout) in (int, float) and 0 < timeout <= 60,
                'Invalid typed MCP time budget.')
        action = request['action']
        job_id, attempt_id, bound = self._ids(request)
        attempt_root = self._relative(request['attempt_root'])
        source = self._source(request)
        if action in ('probe', 'inspect'):
            parameters = {'attempt_root': attempt_root, 'source': source}
            backend_action = BackendAction.INSPECT
        elif action == 'build':
            parameters = {
                'attempt_root': attempt_root, 'source': source,
                'output': self._relative(request['output']),
                'adapter': request['adapter'], 'settings': request['settings'],
                'motion': request['motion'],
            }
            backend_action = BackendAction.CONSTRUCT
        else:
            frames = [1, request['settings']['frames'] + 1
                      if request['settings']['clip_kind'] == 'loop'
                      else request['settings']['frames']]
            images = []
            states = []
            builds = []
            inventory = None
            for frame in frames:
                target = self._relative(str(Path(request['output']) / f'smoke-{frame}.png'))
                result = self.backend.execute(BackendRequest(
                    job_id, attempt_id, BackendAction.STILL, bound,
                    JsonObject.from_dict({'attempt_root': attempt_root, 'source': source,
                                          'output': target, 'frame': frame,
                                          'width': 320, 'height': 180})), tick=tick).to_dict()
                builds.append(result['build'])
                inventory = result['inventory']
                images.append(str(self.ws.path(result['image']['path'])))
                states.append(result['endpoint_transforms'])
            require(builds[0] == builds[1], 'Blender build changed between stills.')
            payload = {'schema_version': 1, 'action': action, 'ok': True,
                       'build': builds[0], 'inventory': inventory,
                       'smoke': {'images': images, 'frames': frames,
                                 'endpoint_transforms': states,
                                 'scope': 'bounded typed MCP technical smoke only; visual review pending'}}
            return self._report(request, payload)
        result = self.backend.execute(BackendRequest(
            job_id, attempt_id, backend_action, bound,
            JsonObject.from_dict(parameters)), tick=tick).to_dict()
        check_build(result['build'])
        payload = {'schema_version': 1, 'action': action, 'ok': True,
                   'build': result['build']}
        if action == 'inspect':
            payload['inventory'] = result['inventory']
        elif action == 'build':
            payload.update(inventory=result['inventory'],
                           scene=str(self.ws.path(result['scene']['path'])),
                           configured=result['configured'])
        return self._report(request, payload)

    def _report(self, request, payload):
        report = self._relative(request['report'])
        self.ws._create(report, encode_json(payload))
        return {'result': decode_json(self.ws.read_bytes(report)),
                'report': binding(self.ws, report), 'tool': self.identity()}
