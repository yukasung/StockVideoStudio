"""Runtime MCP SDK transport boundaries; no live server required."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from stock_video_studio.blender_mcp import SCENE_TOOL, STATUS_TOOL
from stock_video_studio.configuration import ContractError
from stock_video_studio.mcp_contracts import (
    Discovery, EvidenceKind, FailureCode, JsonObject, ToolCall, ToolSpec,
    TransportFailure,
)
from stock_video_studio.mcp_sdk_transport import (
    CapturedReadOnlyTransport, McpSdkReadOnlyTransport, SERVER_PACKAGE,
    StdioConfig, _reply_payload,
)

FIXTURE = ROOT / 'tests/fixtures/mcp/mcp-for-blender-readonly-v002.json'


def captured():
    value = json.loads(FIXTURE.read_bytes())
    discovery = Discovery(
        value['server_id'], value['provenance']['source_revision'], 'sdk-test-epoch',
        tuple(ToolSpec(item['name'], JsonObject.from_dict(item['input_schema']))
              for item in value['tools']), EvidenceKind.OBSERVED)
    status_args = JsonObject.from_dict({})
    scene_args = JsonObject.from_dict({'fields': ['settings'], 'limit': 50})
    return CapturedReadOnlyTransport(discovery, {
        (STATUS_TOOL, status_args.sha256): JsonObject.from_dict(
            {'isError': False, 'structuredContent': {'result': 'status'}}),
        (SCENE_TOOL, scene_args.sha256): JsonObject.from_dict(
            {'isError': False, 'structuredContent': {'result': 'scene'}}),
    })


class RuntimeTransportTests(unittest.TestCase):
    def test_construction_is_inert_and_sdk_import_is_lazy(self):
        before = {name for name in sys.modules if name == 'mcp' or name.startswith('mcp.')}
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')), \
             patch('builtins.open', side_effect=AssertionError('file I/O forbidden')):
            transport = McpSdkReadOnlyTransport()
        self.assertEqual(transport.config.package, SERVER_PACKAGE)
        self.assertEqual(before, {name for name in sys.modules if name == 'mcp' or name.startswith('mcp.')})

    def test_config_rejects_unreviewed_command_package_and_timeouts(self):
        for values in ({'command': 'python'}, {'package': 'mcp-for-blender@latest'},
                       {'call_timeout_seconds': 0}, {'startup_timeout_seconds': 61}):
            with self.subTest(values=values), self.assertRaises(ContractError):
                StdioConfig(**values)

    def test_captured_transport_allows_only_exact_read_only_calls_and_epoch(self):
        transport = captured(); discovery = transport.discover()
        allowed = ToolCall('one', discovery.connection_epoch, STATUS_TOOL,
                           JsonObject.from_dict({}), 10)
        self.assertEqual(transport.call(allowed).payload.to_dict()['structuredContent']['result'],
                         'status')
        denied = ToolCall('two', discovery.connection_epoch, STATUS_TOOL,
                          JsonObject.from_dict({'user_prompt': 'unexpected'}), 10)
        wrong_epoch = ToolCall('three', 'other-epoch', STATUS_TOOL,
                               JsonObject.from_dict({}), 10)
        for call, code in ((denied, FailureCode.DENIED),
                           (wrong_epoch, FailureCode.SESSION_CHANGED)):
            with self.subTest(call=call), self.assertRaises(TransportFailure) as caught:
                transport.call(call)
            self.assertIs(caught.exception.code, code)
        self.assertFalse(transport.cancel('one').accepted)

    def test_sdk_result_is_reduced_to_safe_adapter_envelope(self):
        class Result:
            def model_dump(self, **_):
                return {'isError': False, 'structuredContent': {'result': 'ok'},
                        'meta': {'private': 'drop-me'}, 'resultType': 'tool'}
        self.assertEqual(_reply_payload(Result()).to_dict(),
                         {'isError': False, 'structuredContent': {'result': 'ok'}})


if __name__ == '__main__': unittest.main()
