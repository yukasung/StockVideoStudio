"""Workspace paths and immutable writes for trusted local single-worker use.

Reject all symlinks/reparse points, including internal ones. The lock coordinates
writers using this service; it is not a sandbox against other local processes.
"""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import stat
import unicodedata
import uuid


class WorkspaceError(ValueError):
    """Invalid workspace, unsafe path or unsupported write."""


class WorkspaceBusyError(WorkspaceError):
    """Another writer or a preserved interrupted lock requires review."""


def _linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
    )


def _key(name):
    return unicodedata.normalize('NFC', name).casefold()


def _parts(relative):
    if not isinstance(relative, str) or not relative or '\\' in relative:
        raise WorkspaceError('Use a nonempty forward-slash relative path.')
    parts = relative.split('/')
    for name in parts:
        stem = name.split('.')[0].upper()
        if (name in ('', '.', '..') or name[-1:] in (' ', '.')
                or any(ord(c) < 32 or c in '<>:"|?*' or ord(c) == 127 for c in name)
                or stem in ('CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$')
                or re.fullmatch(r'(COM|LPT)[1-9¹²³]', stem)
                or len(name.encode('utf-8')) > 240):
            raise WorkspaceError('Unsafe or nonportable path component.')
    if _key(parts[0]) in ('.git', '.workspace-write.lock'):
        raise WorkspaceError('Repository/control paths are not artifact destinations.')
    return parts


class Workspace:
    def __init__(self, root):
        original = Path(root).absolute()
        for ancestor in reversed((original, *original.parents)):
            if os.path.lexists(ancestor) and _linked(ancestor):
                raise WorkspaceError('Workspace ancestors must not be symlinks or reparse points.')
        self.root = original.resolve(strict=True)
        for marker in ('AGENTS.md', 'README.md', '.python-version'):
            path = self.root / marker
            if not path.is_file() or _linked(path):
                raise WorkspaceError('Workspace markers are missing or linked.')
        if not (self.root / 'README.md').read_text(encoding='utf-8').startswith('# StockVideoStudio'):
            raise WorkspaceError('Not a StockVideoStudio workspace.')

    @classmethod
    def discover(cls, start):
        """Find the nearest marker set; never assume the shell cwd is the root."""
        start = Path(start).absolute()
        if start.is_file():
            start = start.parent
        for candidate in (start, *start.parents):
            if all((candidate / marker).exists() for marker in
                   ('AGENTS.md', 'README.md', '.python-version')):
                return cls(candidate)
        raise WorkspaceError('StockVideoStudio workspace not found.')

    def path(self, relative):
        """Validate without creating anything, including nonexistent suffixes."""
        path = self.root
        for name in _parts(relative):
            if path.exists():
                if not path.is_dir():
                    raise WorkspaceError('A parent is not a directory.')
                for existing in path.iterdir():
                    if _key(existing.name) == _key(name) and existing.name != name:
                        raise WorkspaceError('Case/Unicode filename collision.')
            path = path / name
            if os.path.lexists(path) and _linked(path):
                raise WorkspaceError('Symlinks and junctions are not permitted.')
        if not path.resolve(strict=False).is_relative_to(self.root):
            raise WorkspaceError('Path escapes workspace.')
        return path

    @contextmanager
    def _writer(self):
        lock = self.root / '.workspace-write.lock'
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise WorkspaceBusyError('Writer lock exists; inspect it rather than overwrite it.') from None
        identity = os.fstat(fd)
        try:
            os.write(fd, str(os.getpid()).encode('ascii'))
            yield
        finally:
            os.close(fd)
            # Remove only our newly created lock, never a replacement or pre-existing file.
            if os.path.lexists(lock):
                current = lock.lstat()
                if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
                    lock.unlink()

    def _destination(self, relative):
        parts = _parts(relative)
        if [_key(p) for p in parts[:2]] == ['templates', 'blender']:
            raise WorkspaceError('Master template tree is read-only to production services.')
        return self.path(relative)

    def _parents(self, relative):
        parts = _parts(relative)
        for index in range(1, len(parts)):
            parent = self.path('/'.join(parts[:index]))
            parent.mkdir(exist_ok=True)

    def _create(self, relative, data):
        path = self._destination(relative)
        self._parents(relative)
        path = self._destination(relative)
        # xb is exclusive on Windows and POSIX; no append/overwrite path exists.
        with path.open('xb') as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        return path

    def create_bytes(self, relative, data):
        if not isinstance(data, bytes):
            raise TypeError('Artifact payload must be bytes.')
        with self._writer():
            return self._create(relative, data)

    def create_text(self, relative, text):
        return self.create_bytes(relative, text.encode('utf-8'))

    def read_bytes(self, relative):
        path = self.path(relative)
        if not stat.S_ISREG(path.lstat().st_mode):
            raise WorkspaceError('Only regular artifact files can be read.')
        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
        with os.fdopen(os.open(path, flags), 'rb') as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise WorkspaceError('Only regular artifact files can be read.')
            return source.read()

    def update_projection(self, relative, data, *, expected_sha256):
        """CAS update of ONLY project-root project.json/metadata.md, preserving history.

        Caller owns schema/state validation (later phases). Returns preserved history
        path. A mismatch has no artifact changes. Partial/staged files survive errors.
        """
        parts = _parts(relative)
        if (len(parts) != 4 or parts[0] != 'projects'
                or not re.fullmatch(r'\d{6}', parts[1])
                or parts[-1] not in ('project.json', 'metadata.md')):
            raise WorkspaceError('Only explicitly managed project summaries may be replaced.')
        if not isinstance(data, bytes):
            raise TypeError('Projection payload must be bytes.')
        with self._writer():
            old = self.read_bytes(relative)
            if hashlib.sha256(old).hexdigest() != expected_sha256:
                raise WorkspaceError('Projection changed; reread before updating.')
            suffix = uuid.uuid4().hex
            history = relative + '.history-' + suffix
            self._create(history, old)
            pending = relative + '.pending-' + suffix
            stage = self._create(pending, data)
            target = self._destination(relative)
            os.replace(stage, target)
            return self.path(history)
