"""Inert client for the project-local Blender extension loopback protocol."""
import os
import json
from pathlib import Path
import socket

from .configuration import ContractError, require


PROTOCOL_VERSION = 1
MAX_MESSAGE_BYTES = 262144
SESSION_CONFIG = 'runtime/private/blender-bridge-session-v001.json'


def _local_configuration(path=None):
    target = Path(path or os.environ.get('SVS_BRIDGE_CONFIG', SESSION_CONFIG))
    require(not target.is_absolute() or path is not None or os.environ.get('SVS_BRIDGE_CONFIG'),
            'Absolute bridge config requires explicit configuration.')
    try:
        value = json.loads(target.resolve().read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError):
        raise ContractError('Private bridge session configuration is unavailable.') from None
    require(type(value) is dict and set(value) ==
            {'protocol', 'host', 'port', 'token', 'workspace'} and
            value['protocol'] == PROTOCOL_VERSION and value['host'] == '127.0.0.1' and
            type(value['port']) is int and 1024 <= value['port'] <= 65535 and
            type(value['token']) is str and len(value['token']) >= 32 and
            Path(value['workspace']).resolve() == Path.cwd().resolve(),
            'Private bridge session configuration does not match this workspace.')
    return value


def _canonical(value):
    import json
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'),
                     ensure_ascii=False, allow_nan=False).encode('utf-8')
    require(len(raw) <= MAX_MESSAGE_BYTES, 'Bridge message exceeds byte budget.')
    return raw


def _frame(value):
    import struct
    raw = _canonical(value)
    return struct.pack('!I', len(raw)) + raw


def _receive_exact(stream, size):
    blocks = []
    while size:
        block = stream.recv(size)
        if not block:
            raise OSError('Bridge closed before response.')
        blocks.append(block); size -= len(block)
    return b''.join(blocks)


def _receive(stream):
    import json
    import struct
    size = struct.unpack('!I', _receive_exact(stream, 4))[0]
    require(0 < size <= MAX_MESSAGE_BYTES, 'Invalid bridge response size.')
    value = json.loads(_receive_exact(stream, size).decode('utf-8'))
    require(type(value) is dict, 'Invalid bridge response.')
    return value


class BlenderBridgeClient:
    """Construction is inert; each explicit command uses one loopback socket."""
    def __init__(self, *, host='127.0.0.1', port=None, token=None, config_path=None,
                 timeout_seconds=65, socket_factory=None):
        if port is None or token is None:
            config = _local_configuration(config_path)
            host = config['host'] if host is None else host
            port = config['port'] if port is None else port
            token = config['token'] if token is None else token
        require(host == '127.0.0.1' and type(port) is int and 1024 <= port <= 65535,
                'Only configured loopback bridge access is allowed.')
        require(type(token) is str and len(token) >= 32 and '\x00' not in token,
                'Private bridge token is missing or too short.')
        require(type(timeout_seconds) in (int, float) and 0 < timeout_seconds <= 70,
                'Invalid bridge timeout.')
        self.host = host; self.port = port; self._token = token
        self.timeout_seconds = timeout_seconds
        self._socket_factory = socket_factory or socket.create_connection

    def _request(self, value):
        request = {'protocol': PROTOCOL_VERSION, 'token': self._token, **value}
        try:
            with self._socket_factory((self.host, self.port), self.timeout_seconds) as stream:
                stream.settimeout(self.timeout_seconds)
                stream.sendall(_frame(request))
                result = _receive(stream)
        except (OSError, TimeoutError, ValueError, UnicodeError):
            raise ContractError('Blender bridge unavailable or response invalid.') from None
        require(result.get('state') != 'protocol_error', 'Blender bridge rejected request.')
        return result

    def call(self, operation, arguments):
        result = self._request({'command': 'call', 'operation': operation,
                                'arguments': arguments, 'wait_seconds': 60})
        require(result.get('state') in ('completed', 'completed_after_cancel'),
                'Blender bridge operation did not complete safely.')
        require(type(result.get('result')) is dict, 'Blender bridge result missing.')
        return result['result']

    def status(self, request_id):
        require(type(request_id) is str and len(request_id) == 64,
                'Invalid bridge request identity.')
        return self._request({'command': 'status', 'request_id': request_id})

    def cancel(self, request_id):
        require(type(request_id) is str and len(request_id) == 64,
                'Invalid bridge request identity.')
        return self._request({'command': 'cancel', 'request_id': request_id})
