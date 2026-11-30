"""Offline tests for the project-local typed Blender bridge runtime."""
import importlib.util
from pathlib import Path
import json
import socket
import sys
import tempfile
import types
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from stock_video_studio.blender_bridge_client import BlenderBridgeClient
from stock_video_studio.blender_bridge_server import create_server
from stock_video_studio.mcp_scene_backend import EXPECTED_SCHEMAS


def extension_modules():
    base = ROOT / 'blender_extension/stock_video_studio_bridge'
    package_name = '_svs_bridge_test_package'
    package = types.ModuleType(package_name)
    package.__path__ = [str(base)]
    sys.modules[package_name] = package
    loaded = {}
    for name in ('protocol', 'operations', 'runtime'):
        spec = importlib.util.spec_from_file_location(
            f'{package_name}.{name}', base / f'{name}.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        loaded[name] = module
    return loaded


class BridgeRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = extension_modules()

    def runtime(self):
        token = 'test-only-token-' + 'x' * 32
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(('127.0.0.1', 0)); port = listener.getsockname()[1]
        listener.close()
        runtime = self.modules['runtime'].BridgeRuntime(
            object(), str(ROOT), token, port=port)
        return runtime, token

    def arguments(self):
        return {'job_id': str(uuid4()), 'attempt_id': str(uuid4()), 'binding_sha256': 'c' * 64,
                'source': None, 'attempt_root': 'runtime', 'autoexec': False}

    def test_protocol_key_is_canonical_and_bounded(self):
        protocol = self.modules['protocol']
        arguments = self.arguments()
        left = protocol.request_key('inspect', arguments)
        right = protocol.request_key('inspect', dict(reversed(list(arguments.items()))))
        self.assertEqual(left, right); self.assertEqual(len(left), 64)
        with self.assertRaises(ValueError):
            protocol.canonical_bytes({'large': 'x' * protocol.MAX_MESSAGE_BYTES})

    def test_duplicate_call_reuses_attempt_and_reconnect_returns_result(self):
        runtime, token = self.runtime()
        original = self.modules['runtime'].execute
        self.modules['runtime'].execute = lambda bpy, root, operation, arguments: {'ok': True}
        self.addCleanup(setattr, self.modules['runtime'], 'execute', original)
        arguments = self.arguments()
        first = runtime.submit('inspect', arguments)
        second = runtime.submit('inspect', dict(arguments))
        self.assertIs(first, second)
        runtime.tick()
        self.assertEqual(runtime.status(first.request_id)['state'], 'completed')
        runtime.start(); self.addCleanup(runtime.stop)
        client = BlenderBridgeClient(port=runtime.port, token=token)
        found = client.status(first.request_id)
        self.assertEqual(found['result'], {'ok': True})

    def test_bounded_cube_rotation(self):
        import math
        from stock_video_studio.blender import motions
        from stock_video_studio.blender_scripts.scene_math import value
        motion = dict(object='Cube', kind='rotation-range', axis=2, base=0, amplitude=math.pi/2, cycles=1)
        motions([motion], 'start-end')
        with self.assertRaises(ValueError):
            motions([motion], 'loop')
        for frame in range(1, 61):
            for evaluate in (value, self.modules['operations'].motion_value):
                self.assertAlmostEqual(math.degrees(evaluate(frame, 60, motion)), 90*(frame-1)/59)

    def test_cancel_only_certifies_queued_stop(self):
        runtime, _ = self.runtime()
        queued = runtime.submit('inspect', self.arguments())
        receipt = runtime.cancel(queued.request_id)
        self.assertTrue(receipt['stopped']); self.assertEqual(receipt['state'], 'cancelled')
        started = runtime.submit('inspect', self.arguments())
        started.state = 'started'
        receipt = runtime.cancel(started.request_id)
        self.assertFalse(receipt['stopped']); self.assertEqual(receipt['state'], 'started')

    def test_save_copy_exclusively_publishes_without_configure(self):
        from unittest.mock import Mock, patch
        ops = self.modules['operations']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'input.blend').write_bytes(b'fixture source')
            args = dict(self.arguments(), attempt_root='.', source=ops.fingerprint(
                root / 'input.blend', 'input.blend'), output='new.blend', overwrite=False)
            api = Mock()
            api.data.is_dirty = False
            api.context.scene.render.engine = 'BLENDER_EEVEE'
            api.app.version = (5, 3, 0)
            api.app.build_hash = b'fixture'
            def save(filepath, copy, **options):
                self.assertIs(copy, True)
                Path(filepath).write_bytes(b'fixture saved')
                return {'FINISHED'}
            api.ops.wm.save_as_mainfile.side_effect = save
            with patch.object(ops, 'open_source', return_value=dict.fromkeys(
                    ('drivers', 'simulation', 'autoexec_failed', 'external_output_nodes'), False)), patch.object(
                    ops, 'configure', side_effect=AssertionError):
                ops.execute(api, root, 'save_copy', args)
                with self.assertRaises(RuntimeError):
                    ops.execute(api, root, 'save_copy', args)
            self.assertEqual((root / 'input.blend').read_bytes(), b'fixture source')
            self.assertEqual((root / 'new.blend').read_bytes(), b'fixture saved')
            api.ops.wm.save_as_mainfile.assert_called_once()

    def test_bad_token_is_rejected_without_running_work(self):
        runtime, token = self.runtime(); runtime.start(); self.addCleanup(runtime.stop)
        wrong = BlenderBridgeClient(port=runtime.port, token='z' * 40)
        with self.assertRaises(Exception):
            wrong.status('0' * 64)
        self.assertEqual(runtime._attempts, {})

    def test_session_config_is_absent_only_reusable_and_mismatch_preserved(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); (root / 'AGENTS.md').write_text('test', encoding='utf-8')
            runtime_module = self.modules['runtime']
            first = runtime_module.session_configuration(root, 19877)
            target = root / runtime_module.SESSION_CONFIG
            original = target.read_bytes()
            second = runtime_module.session_configuration(root, 19877)
            self.assertEqual(first, second); self.assertEqual(target.read_bytes(), original)
            with self.assertRaises(ValueError):
                runtime_module.session_configuration(root, 19878)
            self.assertEqual(target.read_bytes(), original)

    def test_client_can_read_explicit_private_config_without_connecting(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'session.json'
            target.write_text(json.dumps({
                'protocol': 1, 'host': '127.0.0.1', 'port': 19877,
                'token': 't' * 48, 'workspace': str(ROOT.resolve()),
            }), encoding='utf-8')
            client = BlenderBridgeClient(config_path=target)
            self.assertEqual(client.port, 19877)

    def test_mcp_server_publishes_only_exact_reviewed_schemas(self):
        # The legacy inert-import test intentionally requires that no MCP SDK
        # module remains loaded before it runs. Keep this focused server test
        # isolated instead of making repository results depend on test order.
        before = set(sys.modules)
        try:
            fake = type('Client', (), {'call': lambda self, operation, arguments: {}})()
            server = create_server(fake)
            for name, schema in EXPECTED_SCHEMAS.items():
                self.assertEqual(server.get_tool_input_schema(name), schema)
            self.assertIsNone(server.get_tool_input_schema('execute_blender_code'))
        finally:
            for name in list(sys.modules):
                if name not in before and (name == 'mcp' or name.startswith('mcp.')):
                    del sys.modules[name]


if __name__ == '__main__':
    unittest.main()
