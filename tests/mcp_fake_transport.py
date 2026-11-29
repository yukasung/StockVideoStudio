"""Test-only strict offline transport; never imported by application routes."""
from dataclasses import dataclass, field

from stock_video_studio.configuration import require
from stock_video_studio.mcp_contracts import (
    CancelReceipt, Discovery, EvidenceKind, ToolCall, ToolReply, TransportFailure,
)


@dataclass(frozen=True, slots=True)
class ExpectedCall:
    request: ToolCall
    outcome: ToolReply | TransportFailure = field(repr=False)


class FakeMcpTransport:
    """Consumes explicit expectations once. No retry, clock, network or files.

    Records local call IDs only, not payloads. Invalid/mismatched calls consume
    nothing; a scripted transport failure consumes the attempt and retains its
    ID so a lost reply cannot silently become a replay.
    """
    def __init__(self, discovery, calls=(), cancellations=()):
        require(type(discovery) is Discovery and discovery.evidence_kind is EvidenceKind.FIXTURE,
                'Fake transport requires fixture-only discovery.')
        require(type(calls) is tuple and all(type(c) is ExpectedCall for c in calls),
                'Expected immutable scripted call tuple.')
        require(type(cancellations) is tuple and all(type(c) is CancelReceipt for c in cancellations),
                'Expected immutable cancellation tuple.')
        ids = []
        for item in calls:
            require(type(item.request) is ToolCall, 'Invalid scripted request.')
            require(type(item.outcome) in (ToolReply, TransportFailure), 'Invalid scripted outcome.')
            require(item.request.connection_epoch == discovery.connection_epoch, 'Scripted epoch mismatch.')
            require(item.request.tool in {t.name for t in discovery.tools}, 'Unknown scripted tool.')
            if type(item.outcome) is ToolReply:
                require((item.outcome.request_id, item.outcome.connection_epoch) ==
                        (item.request.request_id, item.request.connection_epoch), 'Scripted reply mismatch.')
            ids.append(item.request.request_id)
        require(len(ids) == len(set(ids)), 'Duplicate scripted request IDs.')
        require(all(c.connection_epoch == discovery.connection_epoch and c.request_id in ids
                    for c in cancellations), 'Invalid scripted cancellation target.')
        self._discovery = discovery
        self._calls = tuple(ExpectedCall(c.request, TransportFailure(c.outcome.code, c.outcome.execution_state))
                            if type(c.outcome) is TransportFailure else c for c in calls)
        self._cancellations = cancellations
        self._index = 0
        self._cancel_index = 0
        self._seen = set()
        self._history = []

    @property
    def evidence_kind(self):
        return EvidenceKind.FIXTURE

    @property
    def history(self):
        return tuple(self._history)

    def discover(self):
        return self._discovery

    def call(self, request):
        require(type(request) is ToolCall, 'Expected tool call.')
        require(request.request_id not in self._seen, 'Request replay rejected.')
        require(self._index < len(self._calls), 'Unexpected unscripted call.')
        item = self._calls[self._index]
        require(request == item.request, 'Call does not match next fixture expectation.')
        self._seen.add(request.request_id)
        self._index += 1
        self._history.append(('call', request.request_id))
        if type(item.outcome) is TransportFailure:
            # Raise a fresh safe exception, not one retaining a prior traceback.
            raise TransportFailure(item.outcome.code, item.outcome.execution_state)
        return item.outcome

    def cancel(self, request_id):
        require(type(request_id) is str, 'Expected cancellation request ID.')
        require(request_id in self._seen, 'Cancellation requires an attempted call.')
        require(self._cancel_index < len(self._cancellations), 'Unexpected unscripted cancellation.')
        result = self._cancellations[self._cancel_index]
        require(result.request_id == request_id, 'Cancellation does not match next expectation.')
        self._cancel_index += 1
        self._history.append(('cancel', request_id))
        return result

    def assert_exhausted(self):
        require(self._index == len(self._calls) and self._cancel_index == len(self._cancellations),
                'Unconsumed fake transport expectations.')
