# SPDX-License-Identifier: GPL-3.0-or-later
"""Authenticated loopback runtime. Blender work runs only from timer ticks."""
from dataclasses import dataclass, field
import hmac
import json
import os
from pathlib import Path
import queue
import secrets
import socket
import threading
import time

from .operations import execute
from .protocol import (ALLOWED_OPERATIONS, PROTOCOL_VERSION, encode_frame,
                       receive_frame, request_key, validate_arguments)


SESSION_CONFIG = "runtime/private/blender-bridge-session-v001.json"


def session_configuration(workspace_root, port):
    """Create once or verify the private local session configuration."""
    root = Path(workspace_root).resolve()
    if not root.is_dir() or not (root / "AGENTS.md").is_file():
        raise ValueError("Configured workspace is not StockVideoStudio.")
    target = root / SESSION_CONFIG
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        value = json.loads(target.read_text(encoding="utf-8"))
        expected = {"protocol", "host", "port", "token", "workspace"}
        if (type(value) is not dict or set(value) != expected
                or value["protocol"] != PROTOCOL_VERSION
                or value["host"] != "127.0.0.1" or value["port"] != port
                or value["workspace"] != str(root)
                or type(value["token"]) is not str or len(value["token"]) < 32):
            raise ValueError("Existing bridge session configuration does not match.")
        return value
    value = {"protocol": PROTOCOL_VERSION, "host": "127.0.0.1", "port": port,
             "token": secrets.token_urlsafe(48), "workspace": str(root)}
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(target, flags, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, sort_keys=True, separators=(",", ":"))
            stream.write("\n")
    except Exception:
        # Preserve the partial configuration for explicit review; never clean it silently.
        raise
    return value


@dataclass
class Attempt:
    request_id: str
    operation: str
    arguments: dict
    state: str = "queued"
    result: dict | None = None
    error: str | None = None
    cancel_requested: bool = False
    completed: threading.Event = field(default_factory=threading.Event, repr=False)


class BridgeRuntime:
    def __init__(self, bpy, workspace_root, token, host="127.0.0.1", port=9877):
        if host != "127.0.0.1" or not token or not 1024 <= port <= 65535:
            raise ValueError("Bridge requires token-authenticated loopback configuration.")
        self.bpy = bpy
        self.timer_callback = self.tick
        self.workspace_root = workspace_root
        self.token = token
        self.host = host
        self.port = port
        self._attempts = {}
        self._queue = queue.Queue()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._listener = None
        self._thread = None

    def start(self):
        if self._thread is not None:
            raise RuntimeError("Bridge already started.")
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((self.host, self.port))
        listener.listen(4)
        listener.settimeout(.25)
        self._listener = listener
        self.port = listener.getsockname()[1]
        self._thread = threading.Thread(target=self._serve, name="svs-bridge", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._listener is not None:
            self._listener.close()
        if self._thread is not None:
            self._thread.join(timeout=2)
        self._thread = None
        self._listener = None

    def submit(self, operation, arguments):
        request_id = request_key(operation, arguments)
        with self._lock:
            attempt = self._attempts.get(request_id)
            if attempt is None:
                attempt = Attempt(request_id, operation, arguments)
                self._attempts[request_id] = attempt
                self._queue.put(attempt)
        return attempt

    def cancel(self, request_id):
        with self._lock:
            attempt = self._attempts.get(request_id)
            if attempt is None:
                return {"request_id": request_id, "state": "unknown", "stopped": False}
            attempt.cancel_requested = True
            if attempt.state == "queued":
                attempt.state = "cancelled"
                attempt.completed.set()
                stopped = True
            else:
                stopped = False
            return {"request_id": request_id, "state": attempt.state, "stopped": stopped}

    def status(self, request_id):
        with self._lock:
            attempt = self._attempts.get(request_id)
            if attempt is None:
                return {"request_id": request_id, "state": "unknown"}
            value = {"request_id": request_id, "state": attempt.state,
                     "cancel_requested": attempt.cancel_requested}
            if attempt.result is not None:
                value["result"] = attempt.result
            if attempt.error is not None:
                value["error"] = attempt.error
            return value

    def tick(self):
        try:
            attempt = self._queue.get_nowait()
        except queue.Empty:
            return .05
        with self._lock:
            if attempt.state == "cancelled":
                return .01
            attempt.state = "started"
        try:
            result = execute(self.bpy, self.workspace_root, attempt.operation, attempt.arguments)
            with self._lock:
                attempt.result = result
                attempt.state = "completed_after_cancel" if attempt.cancel_requested else "completed"
        except Exception as exc:
            # Do not return Blender exception/path details over the socket.
            trace = exc.__traceback__
            location = "dispatch"
            while trace:
                if trace.tb_frame.f_globals.get("__name__") == execute.__module__:
                    location = f"{trace.tb_frame.f_code.co_name}:{trace.tb_lineno}"
                trace = trace.tb_next
            with self._lock:
                attempt.error = f"{type(exc).__name__}@{location}"
                attempt.state = "failed_after_cancel" if attempt.cancel_requested else "failed"
        finally:
            attempt.completed.set()
        return .01

    def _serve(self):
        while not self._stop.is_set():
            try:
                connection, _ = self._listener.accept()
            except (TimeoutError, socket.timeout):
                continue
            except OSError:
                break
            threading.Thread(target=self._connection, args=(connection,), daemon=True).start()

    def _connection(self, connection):
        with connection:
            connection.settimeout(65)
            try:
                request = receive_frame(connection)
                if request.get("protocol") != PROTOCOL_VERSION or not hmac.compare_digest(
                        str(request.get("token", "")), self.token):
                    raise ValueError("Authentication failed.")
                command = request.get("command")
                if command == "call":
                    operation = request.get("operation")
                    arguments = request.get("arguments")
                    validate_arguments(operation, arguments)
                    attempt = self.submit(operation, arguments)
                    deadline = time.monotonic() + min(float(request.get("wait_seconds", 60)), 60)
                    while not attempt.completed.wait(.1) and time.monotonic() < deadline:
                        pass
                    response = self.status(attempt.request_id)
                elif command == "status":
                    response = self.status(request.get("request_id"))
                elif command == "cancel":
                    response = self.cancel(request.get("request_id"))
                else:
                    raise ValueError("Unsupported command.")
                connection.sendall(encode_frame(response))
            except Exception:
                try:
                    connection.sendall(encode_frame({"state": "protocol_error"}))
                except OSError:
                    pass
