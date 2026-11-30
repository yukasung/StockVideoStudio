# SPDX-License-Identifier: GPL-3.0-or-later
"""Bounded length-prefixed JSON protocol shared by the Blender add-on.

This module deliberately has no bpy, file, socket, or thread side effects.
"""
import hashlib
import json
import re
import struct
from uuid import UUID


MAX_MESSAGE_BYTES = 262144
PROTOCOL_VERSION = 1
ALLOWED_OPERATIONS = frozenset(("inspect", "construct", "still", "save_copy"))


def _identity(value):
    if type(value) is not str:
        raise ValueError("Invalid request identity.")
    try:
        return str(UUID(value)) == value
    except ValueError:
        return False


def _binding(value, *, nullable=False):
    if value is None:
        return nullable
    return (type(value) is dict and set(value) == {"path", "sha256", "bytes"}
            and type(value["path"]) is str
            and type(value["sha256"]) is str
            and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]) is not None
            and type(value["bytes"]) is int and value["bytes"] >= 0)


def validate_arguments(operation, value):
    common = {"job_id", "attempt_id", "binding_sha256", "source",
              "attempt_root", "autoexec"}
    extra = {
        "inspect": set(),
        "save_copy": {"output", "overwrite"},
        "construct": {"output", "adapter", "settings", "motion", "overwrite"},
        "still": {"output", "frame", "width", "height", "overwrite"},
    }
    if operation not in ALLOWED_OPERATIONS or type(value) is not dict or set(value) != common | extra[operation]:
        raise ValueError("Arguments do not match the typed bridge contract.")
    if (not _identity(value["job_id"]) or not _identity(value["attempt_id"])
            or type(value["binding_sha256"]) is not str
            or re.fullmatch(r"[0-9a-f]{64}", value["binding_sha256"]) is None
            or type(value["attempt_root"]) is not str or value["autoexec"] is not False):
        raise ValueError("Invalid bridge request binding.")
    if not _binding(value["source"], nullable=operation == "inspect" or operation == "construct"):
        raise ValueError("Invalid source binding.")
    if operation == "save_copy":
        if type(value["output"]) is not str or value["overwrite"] is not False:
            raise ValueError("Invalid save-copy arguments.")
    elif operation == "construct":
        if (type(value["output"]) is not str or type(value["adapter"]) is not str
                or type(value["settings"]) is not dict or type(value["motion"]) is not list
                or value["overwrite"] is not False):
            raise ValueError("Invalid construct arguments.")
    elif operation == "still":
        if (type(value["output"]) is not str or type(value["frame"]) is not int
                or not 0 <= value["frame"] <= 1801
                or (value["width"], value["height"]) not in ((320, 180), (3840, 2160))
                or value["overwrite"] is not False):
            raise ValueError("Invalid still arguments.")
    return value


def canonical_bytes(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(raw) > MAX_MESSAGE_BYTES:
        raise ValueError("Bridge message exceeds the byte budget.")
    return raw


def request_key(operation, arguments):
    validate_arguments(operation, arguments)
    return hashlib.sha256(canonical_bytes({"operation": operation,
                                           "arguments": arguments})).hexdigest()


def encode_frame(value):
    raw = canonical_bytes(value)
    return struct.pack("!I", len(raw)) + raw


def receive_exact(sock, size):
    chunks = []
    remaining = size
    while remaining:
        block = sock.recv(remaining)
        if not block:
            raise EOFError("Bridge connection closed.")
        chunks.append(block)
        remaining -= len(block)
    return b"".join(chunks)


def receive_frame(sock):
    size = struct.unpack("!I", receive_exact(sock, 4))[0]
    if not 0 < size <= MAX_MESSAGE_BYTES:
        raise ValueError("Invalid bridge frame size.")
    value = json.loads(receive_exact(sock, size).decode("utf-8"))
    if type(value) is not dict:
        raise ValueError("Bridge frame must be an object.")
    return value
