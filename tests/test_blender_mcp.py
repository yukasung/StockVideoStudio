"""MCP Step 2 read-only parsing/capability acceptance; fake transport only."""
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from stock_video_studio.blender_mcp import (
    McpForBlenderReadOnlyAdapter, PROTOCOL_VERSION, SERVER_ID,
    SOURCE_REVISION, STATUS_TOOL, SCENE_TOOL, _reply_result,
    readiness_report, validate_discovery,
)
from stock_video_studio.cli import main
from stock_video_studio.configuration import ContractError
from stock_video_studio.mcp_contracts import (
    Discovery, EvidenceKind, FailureCode, JsonObject, ToolCall, ToolReply,
    ToolSpec, TransportFailure,
)
from mcp_fake_transport import ExpectedCall, FakeMcpTransport

FIXTURE = ROOT / 'tests/fixtures/mcp/mcp-for-blender-readonly-v002.json'
FIXTURE_SHA256 = 'b2e4107df2b1831d510101f94ae6b690514a584fca2fa773384890d6195a988d'


def object_(value): return JsonObject.from_dict(value)


def discovery(*, kind=EvidenceKind.FIXTURE, tools=None, server=SERVER_ID,
              revision=SOURCE_REVISION, epoch='fixture-epoch-17'):
    value = json.loads(FIXTURE.read_bytes())
    specs = tuple(ToolSpec(item['name'], object_(item['input_schema'])) for item in value['tools'])
    return Discovery(server, revision, epoch, specs if tools is None else tools, kind)


def request(id_, tool, arguments):
    return ToolCall(id_, 'fixture-epoch-17', tool, object_(arguments), 10)


def reply(call, result, *, structured=True, error=False):
    payload = ({'structuredContent': {'result': result}, 'isError': error}
               if structured else {'content': [{'type': 'text', 'text': result}], 'isError': error})
    return ToolReply(call.request_id, call.connection_epoch, object_(payload))


def status(**changes):
    value = {
        'up_to_date': True, 'protocol_version': 17, 'expected_protocol_version': 17,
        'addon_version': [2, 0],
        'capabilities': ['bpy_api_lookup', 'execute_code', 'get_addon_info',
                         'get_scene_info', 'get_world_state_snapshot', 'set_telemetry_consent'],
        'blender_version': '5.3.0', 'premium_generators': [],
        'libraries': {'polyhaven': 'off'}, 'generators': {'tripo': 'off'},
        'worlds': {'worldlabs': 'off'}, 'media': {'image': 'off', 'video': 'off'},
        'source': 'native', 'warning': None, 'telemetry_consent': False,
        'update_command': 'fixture only', 'after_install': 'fixture only',
    }
    value.update(changes); return value


def scene(label='(unsaved)'):
    return ("Scene 'Scene' | 1 camera, 1 light, 1 mesh | active Cube | selected none | mode OBJECT\n"
            f'{label} | engine BLENDER_EEVEE | frames 1-300 (now 1) at 30 fps | '
            '3840x2160 | camera Camera | HDRI none | unit scale 1.0\n\n'
            'Cube | mesh | at (0.0, 0.0, 0.0) | size 2.0x2.0x2.0')


class ReadOnlyAdapterTests(unittest.TestCase):
    def test_fixture_provenance_and_lf_canonical_hash_are_pinned(self):
        raw = FIXTURE.read_bytes().replace(b'\r\n', b'\n'); value = json.loads(raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(value['package_version'], '2.4.0')
        self.assertEqual(value['initialize_version'], '1.30.0')
        self.assertEqual(value['addon_protocol_version'], PROTOCOL_VERSION)
        self.assertEqual(value['provenance']['source_revision'], SOURCE_REVISION)
        self.assertIn(SOURCE_REVISION, value['provenance']['source_url'])
        self.assertEqual(value['provenance']['upstream_license'], 'MIT')

    def test_discovery_requires_pinned_server_revision_tools_and_schemas(self):
        found = discovery(); self.assertEqual(validate_discovery(found), found)
        cases = [replace(found, server_id='other-server'),
                 replace(found, source_revision='0' * 40),
                 replace(found, tools=found.tools[:1]),
                 replace(found, tools=(replace(found.tools[0], input_schema=object_({'type': 'object'})), found.tools[1]))]
        for value in cases:
            with self.subTest(value=value), self.assertRaises(ContractError): validate_discovery(value)

    def test_readiness_separates_not_configured_fixture_and_observed(self):
        missing = readiness_report(); self.assertEqual(missing['mode'], 'not-configured')
        self.assertFalse(missing['production_ready'])
        fixture = readiness_report(discovery()); self.assertEqual(fixture['mode'], 'fixture-only')
        self.assertIn('fixture_evidence_only', fixture['blockers'])
        observed = readiness_report(discovery(kind=EvidenceKind.OBSERVED))
        self.assertEqual(observed['mode'], 'observed-unverified')
        self.assertFalse(observed['production_ready'])

    def test_structured_and_text_results_normalize_without_echoing_remote_errors(self):
        call = request('status-1', STATUS_TOOL, {}); expected = status()
        for response in (reply(call, json.dumps(expected)), reply(call, json.dumps(expected), structured=False)):
            self.assertEqual(json.loads(_reply_result(response, call)), expected)
        with self.assertRaises(TransportFailure) as caught:
            _reply_result(reply(call, {'private': 'sentinel'}, error=True), call)
        self.assertIs(caught.exception.code, FailureCode.REMOTE_ERROR)
        self.assertNotIn('sentinel', str(caught.exception))

    def test_reply_rejects_correlation_ambiguous_content_and_unknown_envelope(self):
        call = request('status-1', STATUS_TOOL, {})
        cases = [ToolReply('other', call.connection_epoch, object_({'isError': False, 'structuredContent': {'result': {}}})),
                 ToolReply(call.request_id, call.connection_epoch, object_({'isError': False, 'content': []})),
                 ToolReply(call.request_id, call.connection_epoch, object_({'isError': False, 'private': 'x'}))]
        for response in cases:
            with self.subTest(response=response), self.assertRaises(ContractError): _reply_result(response, call)

    def test_inspection_accepts_current_status_and_unsaved_scene_but_never_production(self):
        status_call = request('addon-status-1', STATUS_TOOL, {})
        scene_call = request('scene-info-1', SCENE_TOOL, {'fields': ['settings'], 'limit': 50})
        fake = FakeMcpTransport(discovery(), (
            ExpectedCall(status_call, reply(status_call, json.dumps(status()))),
            ExpectedCall(scene_call, reply(scene_call, scene())),))
        result = McpForBlenderReadOnlyAdapter(fake, ROOT).inspect().to_dict()
        self.assertTrue(result['status']['handshake_verified'])
        self.assertEqual(result['status']['denied_capabilities_present'], ['execute_code', 'set_telemetry_consent'])
        self.assertTrue(result['scene']['unsaved']); self.assertFalse(result['production_ready'])
        fake.assert_exhausted()

    def test_status_rejects_old_protocol_warning_and_missing_read_capability(self):
        for changed in ({'protocol_version': 16, 'up_to_date': False}, {'warning': 'outdated'},
                        {'source': 'error'}, {'capabilities': ['get_addon_info', 'get_scene_info']}):
            call = request('addon-status-1', STATUS_TOOL, {})
            fake = FakeMcpTransport(discovery(), (ExpectedCall(call, reply(call, json.dumps(status(**changed)))),))
            with self.subTest(changed=changed), self.assertRaises(ContractError):
                McpForBlenderReadOnlyAdapter(fake, ROOT).addon_status()

    def test_scene_path_must_be_absolute_and_inside_workspace(self):
        inside = str((ROOT / 'projects' / 'fixture.blend').resolve())
        outside = str((ROOT.parent / 'outside.blend').resolve())
        for label, accepted in ((inside, True), (outside, False), ('relative.blend', False)):
            call = request('scene-info-1', SCENE_TOOL, {'fields': ['settings'], 'limit': 50})
            fake = FakeMcpTransport(discovery(), (ExpectedCall(call, reply(call, scene(label))),))
            adapter = McpForBlenderReadOnlyAdapter(fake, ROOT)
            if accepted: self.assertEqual(adapter.scene_info().to_dict()['file'], 'projects/fixture.blend')
            else:
                with self.assertRaises(ContractError): adapter.scene_info()

    def test_scene_rejects_malformed_or_oversized_text(self):
        for value in ('private text', 'x' * 70000, "Scene 'Scene'\n(unsaved)"):
            call = request('scene-info-1', SCENE_TOOL, {'fields': ['settings'], 'limit': 50})
            fake = FakeMcpTransport(discovery(), (ExpectedCall(call, reply(call, value)),))
            with self.subTest(size=len(value)), self.assertRaises(ContractError):
                McpForBlenderReadOnlyAdapter(fake, ROOT).scene_info()

    def test_construction_is_inert_and_imports_no_sdk_bpy_network_or_process(self):
        fake = FakeMcpTransport(discovery())
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')), \
             patch('builtins.open', side_effect=AssertionError('file I/O forbidden')):
            adapter = McpForBlenderReadOnlyAdapter(fake, ROOT)
        self.assertIs(adapter.transport, fake)
        self.assertFalse(any(name == 'bpy' or name == 'mcp' or name.startswith('mcp.') for name in sys.modules))


class ReadinessCliTests(unittest.TestCase):
    def test_public_readiness_has_no_fake_selector_db_or_transport_startup(self):
        root = ROOT / 'runtime' / 'mcp-readiness-tests' / uuid4().hex; root.mkdir(parents=True)
        for name in ('README.md', 'AGENTS.md', '.python-version'): (root / name).write_bytes((ROOT / name).read_bytes())
        before = set(root.rglob('*')); output = StringIO(); errors = StringIO()
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')), \
             redirect_stdout(output), redirect_stderr(errors):
            code = main(['--workspace', str(root), 'blender', 'mcp-readiness'])
        self.assertEqual(code, 0, errors.getvalue()); value = json.loads(output.getvalue())['result']
        self.assertEqual(value['mode'], 'not-configured'); self.assertFalse(value['production_ready'])
        self.assertEqual(set(root.rglob('*')), before); self.assertFalse((root / 'runtime/studio.sqlite3').exists())


if __name__ == '__main__': unittest.main()
