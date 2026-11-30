"""Step 4 typed MCP Scene integration; fixtures never certify Blender."""
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
import sys
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))

import test_intake as intake_fixtures
import test_scenes as scene_fixtures
import test_previews as preview_fixtures
from stock_video_studio.blender import binding, probe
from stock_video_studio.cli import main
from stock_video_studio.configuration import ContractError
from stock_video_studio.mcp_contracts import (
    BackendAction, BackendRequest, CancelReceipt, Discovery, EvidenceKind,
    ExecutionState, FailureCode, JsonObject, ToolCall, ToolReply, ToolSpec,
    TransportFailure,
)
from stock_video_studio.mcp_scene_backend import (
    CONTRACT_REVISION, EXPECTED_SCHEMAS, SERVER_ID, TypedMcpSceneBackend,
    bridge_readiness, validate_bridge_discovery,
)
from stock_video_studio.mcp_scene_runner import McpSceneRunner
from stock_video_studio.scenes import SceneExecutor, ScenePlans
from stock_video_studio.previews import Previews, PreviewStills
from stock_video_studio.templates import Templates

FIXTURE = ROOT / 'tests/fixtures/mcp/svs-blender-bridge-v002.json'


def discovery(kind=EvidenceKind.FIXTURE):
    value = json.loads(FIXTURE.read_bytes())
    return Discovery(value['server_id'], value['contract_revision'], 'bridge-fixture-1',
        tuple(ToolSpec(item['name'], JsonObject.from_dict(item['input_schema']))
              for item in value['tools']), kind)


class HookTransport:
    def __init__(self, found, hook):
        self.found = found; self.hook = hook; self.calls = []
    @property
    def evidence_kind(self): return self.found.evidence_kind
    def discover(self): return self.found
    def call(self, request):
        self.calls.append(request)
        result = self.hook(request)
        return ToolReply(request.request_id, request.connection_epoch,
                         JsonObject.from_dict({'isError': False,
                                               'structuredContent': {'result': result}}))
    def cancel(self, request_id): return CancelReceipt(request_id, self.found.connection_epoch, False)


class FakeTypedBackend:
    """Typed backend protocol fixture; creates only unique workspace outputs."""
    evidence_kind = EvidenceKind.FIXTURE
    def __init__(self, ws): self.ws = ws; self.actions = []; self.fail_action = None
    def identity(self):
        return JsonObject.from_dict({'server_id': SERVER_ID, 'contract_revision': CONTRACT_REVISION,
                                     'fixture_only': True, 'production_ready': False})
    def execute(self, request, *, tick=None):
        self.actions.append(request.action.value)
        if request.action is self.fail_action:
            raise TransportFailure(FailureCode.RESPONSE_TIMEOUT, ExecutionState.UNKNOWN)
        if tick: tick()
        value = request.parameters.to_dict()
        inventory = {'dependencies': [], 'animated_blocks': [], 'drivers': 0,
                     'simulation': [], 'external_output_nodes': [],
                     'objects': ['SVS_Control'], 'camera': 'Camera'}
        result = {'job_id': request.job_id, 'attempt_id': request.attempt_id,
                  'binding_sha256': request.binding_sha256,
                  'build': scene_fixtures.BUILD, 'inventory': inventory}
        if request.action is BackendAction.CONSTRUCT:
            self.ws._create(value['output'], b'BLENDER-v300 TYPED MCP FIXTURE; NOT A REAL BLENDER FILE')
            result.update(scene=binding(self.ws, value['output']), configured=value['settings'])
        elif request.action is BackendAction.STILL:
            self.ws._create(value['output'], intake_fixtures.png())
            image = binding(self.ws, value['output']); image.update(width=320, height=180)
            matrix = [1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
            result.update(image=image, endpoint_transforms={'fixture-object': matrix})
        return JsonObject.from_dict(result)


class TypedBackendTests(unittest.TestCase):
    def setUp(self):
        base = scene_fixtures.SceneTests(methodName='runTest'); base.setUp()
        self.addCleanup(base.doCleanups); self.base = base

    def request(self, action, parameters):
        return BackendRequest(str(uuid4()), str(uuid4()), action, 'a' * 64,
                              JsonObject.from_dict(parameters))

    def test_fixture_schema_is_exact_and_never_production_ready(self):
        found = validate_bridge_discovery(discovery())
        self.assertEqual(set(EXPECTED_SCHEMAS), {item.name for item in found.tools})
        report = bridge_readiness(found)
        self.assertFalse(report['production_ready'])
        self.assertIn('fixture_evidence_only', report['blockers'])
        self.assertFalse(bridge_readiness()['current_mcp_for_blender_compatible'])
        bad = Discovery('mcp-for-blender', CONTRACT_REVISION, found.connection_epoch,
                        found.tools, found.evidence_kind)
        with self.assertRaises(ContractError): validate_bridge_discovery(bad)

    def test_public_scene_readiness_is_inert_and_reports_current_server_incompatible(self):
        output = StringIO(); errors = StringIO()
        before = os.path.exists(ROOT / 'runtime/studio.sqlite3')
        with redirect_stdout(output), redirect_stderr(errors):
            code = main(['--workspace', str(ROOT), 'blender', 'mcp-scene-readiness'])
        self.assertEqual(code, 0, errors.getvalue())
        value = json.loads(output.getvalue())['result']
        self.assertFalse(value['configured']); self.assertFalse(value['production_ready'])
        self.assertFalse(value['current_mcp_for_blender_compatible'])
        self.assertEqual(os.path.exists(ROOT / 'runtime/studio.sqlite3'), before)

    def test_typed_inspect_correlates_job_attempt_binding_and_drops_no_guards(self):
        root = 'runtime/jobs/typed-' + uuid4().hex; self.base.ws.create_bytes(root + '/keep', b'x')
        expected = {'job_id': None, 'attempt_id': None, 'binding_sha256': 'a' * 64,
                    'build': scene_fixtures.BUILD,
                    'inventory': {'dependencies': [], 'animated_blocks': [], 'drivers': 0,
                                  'simulation': [], 'external_output_nodes': [],
                                  'objects': [], 'camera': 'Camera'}}
        def hook(call):
            args = call.arguments.to_dict(); expected.update(job_id=args['job_id'], attempt_id=args['attempt_id'])
            return expected
        transport = HookTransport(discovery(), hook)
        backend = TypedMcpSceneBackend(transport, self.base.ws,
                                       request_id_factory=lambda: 'bridge-test-1')
        request = self.request(BackendAction.INSPECT,
                               {'attempt_root': root, 'source': None})
        result = backend.execute(request).to_dict()
        self.assertEqual(result['job_id'], request.job_id)
        self.assertEqual(transport.calls[0].tool, 'svs_scene_inspect')
        self.assertFalse(transport.calls[0].arguments.to_dict()['autoexec'])

    def test_existing_or_escaping_output_rejects_before_transport(self):
        root = 'runtime/jobs/typed-' + uuid4().hex; self.base.ws.create_bytes(root + '/occupied.blend', b'old')
        transport = HookTransport(discovery(), lambda _: self.fail('transport must not run'))
        backend = TypedMcpSceneBackend(transport, self.base.ws)
        common = {'attempt_root': root, 'source': None, 'adapter': 'procedural-orbit',
                  'settings': scene_fixtures.config(), 'motion': [scene_fixtures.motion('SVS_Pivot')]}
        for output in (root + '/occupied.blend', '../escape.blend'):
            with self.subTest(output=output), self.assertRaises((ContractError, ValueError)):
                backend.execute(self.request(BackendAction.CONSTRUCT, {**common, 'output': output}))
        self.assertEqual(transport.calls, [])
        self.assertEqual(self.base.ws.read_bytes(root + '/occupied.blend'), b'old')

    def test_construct_verifies_new_output_hash_from_typed_reply(self):
        root = 'runtime/jobs/typed-' + uuid4().hex
        source = root + '/source.blend'; output = root + '/new-scene.blend'
        self.base.ws.create_bytes(source, b'bound source')
        source_item = binding(self.base.ws, source)
        request = self.request(BackendAction.CONSTRUCT, {
            'attempt_root': root, 'source': source_item, 'output': output,
            'adapter': 'template', 'settings': scene_fixtures.config(),
            'motion': [scene_fixtures.motion()],
        })
        def hook(call):
            args = call.arguments.to_dict()
            self.base.ws._create(output, b'BLENDER-v300 typed bridge output')
            return {'job_id': args['job_id'], 'attempt_id': args['attempt_id'],
                    'binding_sha256': args['binding_sha256'],
                    'build': scene_fixtures.BUILD,
                    'inventory': {'dependencies': [], 'animated_blocks': [], 'drivers': 0,
                                  'simulation': [], 'external_output_nodes': [],
                                  'objects': ['SVS_Control'], 'camera': 'Camera'},
                    'scene': binding(self.base.ws, output),
                    'configured': scene_fixtures.config()}
        transport = HookTransport(discovery(), hook)
        result = TypedMcpSceneBackend(transport, self.base.ws).execute(request).to_dict()
        self.assertEqual(result['scene'], binding(self.base.ws, output))
        self.assertFalse(transport.calls[0].arguments.to_dict()['overwrite'])

    def test_scene_executor_uses_typed_backend_and_preserves_existing_guards(self):
        backend = FakeTypedBackend(self.base.ws)
        runner = McpSceneRunner(self.base.ws, backend)
        self.base.runner = runner
        self.base.capability = probe(self.base.ws, runner)
        self.base.templates = Templates(self.base.ws, runner)
        self.base.plans = ScenePlans(self.base.repo, runner)
        allocation, _, _ = self.base.allocate()
        result = SceneExecutor(self.base.repo, runner).execute(allocation['job_id'])
        self.assertEqual(result['state'], 'succeeded')
        self.assertIn('construct', backend.actions)
        self.assertEqual(backend.actions.count('still'), 4)  # template proof + scene proof
        self.assertNotIn('render-frame', backend.actions)
        self.assertFalse((ROOT / 'runtime/studio.sqlite3').exists())

    def test_unknown_started_mutation_stays_running_for_reconciliation(self):
        backend = FakeTypedBackend(self.base.ws); runner = McpSceneRunner(self.base.ws, backend)
        self.base.runner = runner; self.base.capability = probe(self.base.ws, runner)
        self.base.templates = Templates(self.base.ws, runner)
        self.base.plans = ScenePlans(self.base.repo, runner)
        allocation, _, _ = self.base.allocate()
        backend.fail_action = BackendAction.CONSTRUCT
        with self.assertRaises(TransportFailure):
            SceneExecutor(self.base.repo, runner).execute(allocation['job_id'])
        job = self.base.repo.db.execute('SELECT status,process_identity FROM workflow_jobs WHERE id=?',
                                        (allocation['job_id'],)).fetchone()
        self.assertEqual(job['status'], 'running')
        self.assertIsNotNone(job['process_identity'])
        self.assertFalse(self.base.repo.db.execute('SELECT 1 FROM workflow_results WHERE job_id=?',
                                                   (allocation['job_id'],)).fetchone())

    def test_hash_bound_still_approval_gates_motion_preview_publication(self):
        preview_fixtures.PreviewTests.setUpClass()
        self.addCleanup(preview_fixtures.PreviewTests.doClassCleanups)
        case=preview_fixtures.PreviewTests(methodName='runTest');case.setUp()
        self.addCleanup(case.doCleanups)
        service=Previews(case.repo,case.inspector);presentation=case.model.presentations[0]
        job=service.request(case.model.project.id,presentation.id,case.scene,case.profile,
                            round_version='v002',require_still_gate=True)
        stills=PreviewStills(case.repo,FakeTypedBackend(case.ws))
        captured=stills.capture(job,frame=1);self.assertFalse(captured['approved'])
        manifest=case.manifest();manifest['scene_sha256']=json.loads(
            case.flow.job(job)['specification'])['inputs']['scene']['sha256']
        with self.assertRaises(ContractError):service.publish(job,manifest)
        packet=stills.packet(job)
        with self.assertRaises(ContractError):
            stills.review(job,actor='synthetic human',decision='approved',reason='stale fixture',
                          confirmed_binding='0'*64)
        stills.review(job,actor='synthetic human',decision='approved',
                      reason='Fixture still composition accepted only for this test.',
                      confirmed_binding=packet['binding'])
        result=service.publish(job,manifest)
        self.assertEqual(result['state'],'waiting_input')
        self.assertFalse(result['approved'])


if __name__ == '__main__': unittest.main()
