"""Strict JSON configuration using only the Python standard library."""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import re


class ContractError(ValueError):
    """Invalid or unsupported configuration/library contract (no payload values)."""


def require(condition, message):
    if not condition:
        raise ContractError(message)


def fields(value, required, optional=()):
    require(isinstance(value, dict), 'Expected an object.')
    require(set(required) <= value.keys() and value.keys() <= set(required) | set(optional),
            'Missing or unknown fields.')


def text(value):
    require(isinstance(value, str) and bool(value.strip()), 'Expected nonempty text.')


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', value),
            'Invalid stable identifier.')


def version(value):
    require(isinstance(value, str) and re.fullmatch(r'v[0-9]{3,}', value)
            and int(value[1:]) > 0, 'Invalid version; expected v001 or greater.')


def strings(value, *, nonempty=False):
    require(isinstance(value, list) and (not nonempty or bool(value)), 'Expected a text list.')
    for item in value:
        text(item)
    require(len(value) == len(set(value)), 'Duplicate list entries.')


def decode_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'Duplicate JSON keys.')
            result[key] = value
        return result
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                          parse_constant=lambda _: require(False, 'Nonfinite JSON number.'))
    except (UnicodeError, ValueError) as error:
        if isinstance(error, ContractError):
            raise
        raise ContractError('Malformed UTF-8 JSON.') from None


def encode_json(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + '\n').encode('utf-8')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class ConfigResult:
    values: dict
    sources: tuple


def validate_config(value):
    fields(value, ('schema_version', 'python_version', 'timezone', 'render', 'executables'))
    require(type(value['schema_version']) is int and value['schema_version'] == 1,
            'Unsupported configuration schema.')
    require(value['python_version'] == '3.12.15', 'Unsupported interpreter baseline.')
    require(value['timezone'] == 'Asia/Bangkok' or value['timezone'] == 'UTC',
            'Unsupported timezone; use UTC or Asia/Bangkok.')
    # No zoneinfo dependency on Windows tzdata: timezone is a validated contract ID.
    render = value['render']
    fields(render, ('engine', 'workers', 'aspect', 'simulation'))
    require(render['engine'] == 'eevee', 'Only Eevee is enabled initially.')
    require(type(render['workers']) is int and render['workers'] == 1,
            'Only one worker is supported.')
    require(render['aspect'] == '16:9' and render['simulation'] is False,
            'Additional aspects/simulation are deferred.')
    tools = value['executables']
    fields(tools, (), ('blender', 'ffmpeg', 'ffprobe'))
    for path in tools.values():
        text(path)
        require('\x00' not in path and '\n' not in path and '\r' not in path,
                'Invalid executable path.')
    return value


def _merge(base, patch):
    require(isinstance(patch, dict), 'Override must be an object.')
    for key, value in patch.items():
        require(key in base, 'Unknown override field.')
        if isinstance(base[key], dict):
            if key == 'executables':
                require(isinstance(value, dict), 'Executable override must be an object.')
                require(set(value) <= {'blender', 'ffmpeg', 'ffprobe'}, 'Unknown executable key.')
                base[key].update(value)
            else:
                _merge(base[key], value)
        else:
            base[key] = value


def load_config(workspace, *, settings=None, local=None, overrides=None):
    """Defaults → optional workspace settings → ignored local → explicit overrides.

    No environment enumeration, executable launch, path existence fallback or writes.
    Secret values are not supported in this contract. Caller may resolve external
    executable paths later; artifact paths still use the Workspace service.
    """
    sources = []
    raw = workspace.read_bytes('config/defaults.json')
    values = decode_json(raw)
    validate_config(values)
    sources.append(('config/defaults.json', digest(raw)))
    for relative in (settings, local):
        if relative is not None:
            raw = workspace.read_bytes(relative)
            _merge(values, decode_json(raw))
            sources.append((relative, digest(raw)))
    if overrides is not None:
        _merge(values, deepcopy(overrides))
        sources.append(('explicit_overrides', digest(encode_json(overrides))))
    validate_config(values)
    return ConfigResult(deepcopy(values), tuple(sources))
