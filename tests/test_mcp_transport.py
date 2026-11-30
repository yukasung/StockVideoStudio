"""Offline contract acceptance; no Blender, SDK, transport startup or production."""
from dataclasses import FrozenInstanceError, replace
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import types
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from stock_video_studio.configuration import ContractError
from stock_video_studio.mcp_contracts import (
    BackendAction, BackendRequest, BlenderBackend, CancelReceipt, Discovery,
    EvidenceKind, ExecutionState, FailureCode, JsonObject, MAX_JSON_BYTES,
    McpTransport, ToolCall, ToolReply, ToolSpec, TransportFailure,
)
from mcp_fake_transport import ExpectedCall, FakeMcpTransport

FIXTURE = ROOT / 'tests/fixtures/mcp/project-tools-v001.json'
PIN = 'bdab41ed9571e23a83771fcd1dd674039ec9e51c'
FIXTURE_SHA256 = 'b368fd122512c3bc1c897cf5bcc296c89386933e698d15c02ed28efb203c5302'


def object_(value):
    return JsonObject.from_dict(value)


def discovery(epoch='fixture-epoch-1'):
    value = json.loads(FIXTURE.read_bytes())
    return Discovery('djeada-blender-mcp-server', PIN, epoch,
                     tuple(ToolSpec(t['name'], object_(t['input_schema'])) for t in value['tools']),
                     EvidenceKind.FIXTURE)


def call(id='request-1', **kwargs):
    values = dict(request_id=id, connection_epoch='fixture-epoch-1', tool='blender_project_get_info',
                  arguments=object_({'transport': 'bridge'}), timeout_seconds=10)
    values.update(kwargs)
    return ToolCall(**values)


def reply(request, value=None):
    return ToolReply(request.request_id, request.connection_epoch,
                     object_({'structuredContent': {'result': {}}} if value is None else value))


class JsonContractTests(unittest.TestCase):
    def test_snapshot_is_deeply_immutable_and_hash_is_canonical(self):
        source = {'b': [{'x': 1}], 'a': 2}
        value = object_(source)
        source['b'][0]['x'] = 999
        copy = value.to_dict(); copy['b'].clear()
        self.assertEqual(value.to_dict(), {'a': 2, 'b': [{'x': 1}]})
        self.assertEqual(value.sha256, object_({'a': 2, 'b': [{'x': 1}]}).sha256)
        with self.assertRaises(FrozenInstanceError):
            value.raw = b'{}'

    def test_rejects_ambiguous_non_json_and_nonfinite_values_without_echo(self):
        for raw in (b'{"secret":1,"secret":2}', b'{"secret":NaN}', b'{"secret":1e999}',
                    b'[]', b'null', b'\xff', b'{broken'):
            with self.subTest(raw=raw), self.assertRaises(ContractError) as caught:
                JsonObject(raw)
            self.assertNotIn('secret', str(caught.exception))
        for value in ({1: 'private'}, {'x': (1, 2)}, {'x': float('inf')}, {'x': object()}):
            with self.subTest(kind=type(value)), self.assertRaises(ContractError):
                object_(value)

    def test_limits_depth_size_and_cycles(self):
        with self.assertRaises(ContractError):
            JsonObject(b' ' * (MAX_JSON_BYTES + 1))
        with self.assertRaises(ContractError):
            object_({'x': 'z' * MAX_JSON_BYTES})
        nested = {}; nested['x'] = nested
        with self.assertRaises(ContractError):
            object_(nested)
        with self.assertRaises(ContractError):
            object_({'x': [None] * 4097})

    def test_repr_does_not_expose_payload(self):
        request = call(arguments=object_({'token': 'fixture-sensitive-sentinel'}))
        response = reply(request, {'server_text': 'fixture-sensitive-sentinel'})
        for value in (request.arguments, request, response):
            self.assertNotIn('fixture-sensitive-sentinel', repr(value))


class TransportContractTests(unittest.TestCase):
    def test_fixture_provenance_and_content_are_pinned(self):
        raw = FIXTURE.read_bytes()
        value = json.loads(raw)
        self.assertEqual(value['evidence_kind'], 'fixture-only')
        self.assertEqual(value['provenance']['source_revision'], PIN)
        self.assertIn(PIN, value['provenance']['source_url'])
        self.assertEqual(value['provenance']['upstream_license'], 'MIT')
        self.assertIn('not-SDK-discovery', value['schema_origin'])
        canonical = raw.replace(b'\r\n', b'\n')
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), FIXTURE_SHA256)

    def test_call_budget_and_identifiers_are_strict(self):
        for budget in (True, 0, -1, float('nan'), float('inf'), 86401, 10 ** 1000):
            with self.subTest(budget=repr(budget)[:30]), self.assertRaises(ContractError):
                call(timeout_seconds=budget)
        for key, value in (('request_id', ''), ('tool', 'unsafe\nvalue'), ('connection_epoch', '../escape'),
                           ('arguments', {})):
            with self.subTest(key=key), self.assertRaises(ContractError):
                call(**{key: value})

    def test_discovery_hash_is_order_independent_and_schema_sensitive(self):
        found = discovery()
        self.assertEqual(found.tools_sha256, replace(found, tools=tuple(reversed(found.tools))).tools_sha256)
        changed = replace(found.tools[0], input_schema=object_({'type': 'object', 'additionalProperties': True}))
        self.assertNotEqual(found.tools_sha256, replace(found, tools=(changed,) + found.tools[1:]).tools_sha256)
        self.assertFalse(found.production_ready)
        self.assertFalse(replace(found, evidence_kind=EvidenceKind.OBSERVED).production_ready)

    def test_invalid_discovery_and_duplicate_tools_fail(self):
        found = discovery()
        for patch_ in ({'tools': list(found.tools)}, {'tools': (found.tools[0],) * 2},
                       {'source_revision': 'main'}, {'evidence_kind': 'fixture-only'}):
            with self.subTest(patch_=patch_), self.assertRaises(ContractError):
                replace(found, **patch_)
        with self.assertRaises(ContractError):
            ToolSpec('tool', object_({'type': 'array'}))

    def test_failure_taxonomy_does_not_infer_safe_retry_from_code(self):
        for code in FailureCode:
            for state in ExecutionState:
                error = TransportFailure(code, state)
                self.assertEqual(error.requires_reconciliation, state is not ExecutionState.NOT_STARTED)
        self.assertTrue(TransportFailure(FailureCode.QUEUE_TIMEOUT).requires_reconciliation)
        with self.assertRaises(ContractError):
            TransportFailure('raw remote error with secret')

    def test_cancel_acknowledgement_never_means_execution_stopped(self):
        for accepted in (True, False):
            receipt = CancelReceipt('request-1', 'fixture-epoch-1', accepted)
            self.assertFalse(receipt.execution_stopped)
        with self.assertRaises(ContractError):
            CancelReceipt('request-1', 'fixture-epoch-1', 1)

    def test_backend_request_binds_job_attempt_and_inputs_without_approval(self):
        value = BackendRequest(str(uuid4()), str(uuid4()), BackendAction.RENDER_FRAME,
                               'a' * 64, object_({'frame': 1}))
        self.assertEqual(value.parameters.to_dict(), {'frame': 1})
        for key, bad in (('job_id', 'not-a-job'), ('attempt_id', None),
                         ('binding_sha256', 'approved'), ('action', 'render-frame')):
            with self.subTest(key=key), self.assertRaises(ContractError):
                replace(value, **{key: bad})
        self.assertFalse(isinstance(object(), BlenderBackend))


class FakeTransportTests(unittest.TestCase):
    def test_ordered_calls_and_exact_arguments(self):
        first = call(); second = call('request-2')
        fake = FakeMcpTransport(discovery(), (ExpectedCall(first, reply(first)), ExpectedCall(second, reply(second))))
        self.assertIsInstance(fake, McpTransport)
        for invalid in (second, call(arguments=object_({'transport': 'headless'})),
                        call(timeout_seconds=11), call(connection_epoch='new-epoch')):
            with self.assertRaises(ContractError):
                fake.call(invalid)
        self.assertEqual(fake.history, ())
        self.assertEqual(fake.call(first), reply(first))
        self.assertEqual(fake.call(second), reply(second))
        fake.assert_exhausted()
        self.assertEqual(fake.history, (('call', 'request-1'), ('call', 'request-2')))

    def test_no_unconfigured_default_response_and_no_replay(self):
        request = call()
        fake = FakeMcpTransport(discovery(), (ExpectedCall(request, reply(request)),))
        with self.assertRaises(ContractError):
            fake.assert_exhausted()
        fake.call(request)
        for extra in (request, call('request-2')):
            with self.assertRaises(ContractError):
                fake.call(extra)
        fake.assert_exhausted()

    def test_timeouts_are_scripted_without_sleep_retry_or_false_completion(self):
        request = call()
        for state in ExecutionState:
            with self.subTest(state=state):
                fake = FakeMcpTransport(discovery(), (ExpectedCall(request,
                    TransportFailure(FailureCode.RESPONSE_TIMEOUT, state)),))
                with self.assertRaises(TransportFailure) as caught:
                    fake.call(request)
                self.assertIs(caught.exception.execution_state, state)
                self.assertEqual(fake.history, (('call', 'request-1'),))
                with self.assertRaises(ContractError):
                    fake.call(request)
                fake.assert_exhausted()

    def test_script_failure_is_snapshotted_and_history_has_no_arguments(self):
        request = call(arguments=object_({'credential': 'fixture-sensitive-sentinel'}))
        failure = TransportFailure(FailureCode.DISCONNECTED, ExecutionState.UNKNOWN)
        fake = FakeMcpTransport(discovery(), (ExpectedCall(request, failure),))
        failure.execution_state = ExecutionState.NOT_STARTED
        with self.assertRaises(TransportFailure) as caught:
            fake.call(request)
        self.assertTrue(caught.exception.requires_reconciliation)
        self.assertNotIn('fixture-sensitive-sentinel', repr(fake.history))
        self.assertNotIn('fixture-sensitive-sentinel', str(caught.exception))
        fake.assert_exhausted()

    def test_explicit_cancel_after_uncertain_attempt_stays_pending(self):
        request = call()
        fake = FakeMcpTransport(discovery(), (ExpectedCall(request, TransportFailure(FailureCode.DISCONNECTED)),),
                               (CancelReceipt(request.request_id, request.connection_epoch, True),))
        with self.assertRaises(ContractError):
            fake.cancel(request.request_id)
        with self.assertRaises(TransportFailure):
            fake.call(request)
        self.assertFalse(fake.cancel(request.request_id).execution_stopped)
        with self.assertRaises(ContractError):
            fake.cancel(request.request_id)
        fake.assert_exhausted()

    def test_raw_success_error_and_malformed_semantics_are_not_parsed_yet(self):
        examples = json.loads(FIXTURE.read_bytes())['response_examples']
        for payload in [*examples.values(), {'unexpected': 'not a success acknowledgement'}]:
            request = call()
            fake = FakeMcpTransport(discovery(), (ExpectedCall(request, reply(request, payload)),))
            self.assertEqual(fake.call(request).payload.to_dict(), payload)
            self.assertFalse(fake.discover().production_ready)
            fake.assert_exhausted()

    def test_invalid_scripts_cannot_pretend_to_be_observed_or_mix_sessions(self):
        request = call()
        cases = [((ExpectedCall(request, reply(call('other'))),), ()),
                 ((ExpectedCall(request, reply(request)),) * 2, ()),
                 ((ExpectedCall(call(tool='arbitrary-python'), reply(request)),), ()),
                 ((), (CancelReceipt('unknown', 'fixture-epoch-1', True),))]
        for calls, cancels in cases:
            with self.subTest(calls=calls), self.assertRaises(ContractError):
                FakeMcpTransport(discovery(), calls, cancels)
        with self.assertRaises(ContractError):
            FakeMcpTransport(replace(discovery(), evidence_kind=EvidenceKind.OBSERVED))

    def test_no_runtime_install_network_process_or_filesystem_side_effects(self):
        request = call()
        found = discovery()  # Read test fixture before enforcing the I/O barrier.
        contract_code = compile((ROOT / 'src/stock_video_studio/mcp_contracts.py').read_text(),
                                '<offline-contract-import>', 'exec')
        fake_code = compile((ROOT / 'tests/mcp_fake_transport.py').read_text(), '<offline-fake-import>', 'exec')
        probe = types.ModuleType('stock_video_studio._mcp_contract_probe')
        probe.__package__ = 'stock_video_studio'
        fake_probe = types.ModuleType('_mcp_fake_probe')
        before_modules = set(sys.modules)
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(socket, 'create_connection', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')), \
             patch('builtins.open', side_effect=AssertionError('file I/O forbidden')), \
             patch('io.open', side_effect=AssertionError('file I/O forbidden')), \
             patch.dict(sys.modules, {probe.__name__: probe, fake_probe.__name__: fake_probe}):
            # Execute module initialization without replacing classes used by other tests.
            exec(contract_code, probe.__dict__)
            exec(fake_code, fake_probe.__dict__)
            fake = fake_probe.FakeMcpTransport(found, (fake_probe.ExpectedCall(request, reply(request)),))
            fake.call(request); fake.assert_exhausted()
            imported = set(sys.modules) - before_modules
        self.assertFalse(any(n == 'bpy' or n == 'mcp' or n.startswith('mcp.') or n == 'jsonschema'
                             for n in imported))


if __name__ == '__main__':
    unittest.main()
