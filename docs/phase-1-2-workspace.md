# Phase 1.2 — workspace and file protection

Implemented under explicit user authorization, 2026-11-29. Standard library only; no dependencies installed. Phase 1.3 has not started. No production project/media/database/template migration or commit/push performed.

## Service

`src/stock_video_studio/workspace.py` provides the first foundation package. No packaging backend or installed application CLI is required yet.

- `Workspace(root)` validates an explicit root with README.md beginning `# StockVideoStudio`, AGENTS.md and .python-version. It rejects linked root ancestors and linked marker files.
- `Workspace.discover(start)` searches upward for the nearest complete marker set, independently of the shell's current directory. It never creates a workspace.
- `path(relative)` validates a nonempty forward-slash relative path, without creating directories. Absolute/drive/UNC paths, traversal, empty/dot components, Windows reserved names, invalid characters, trailing dot/space and overlong individual names are rejected.
- Existing path components are compared using NFC normalization/casefold to reject case/Unicode collisions even on a case-sensitive host. Exact spelling of existing parents is required.
- All symlinks/junctions/reparse points are rejected, including internal and dangling links. This intentionally narrows allowed paths rather than silently accepting links whose dependencies may change later.
- `create_bytes` / `create_text` allocate absent files exclusively and create parents only on demand. Existing files/directories cannot be appended to, truncated or replaced. Template master tree `templates/blender/` is read-only through this production service, including new versions; master authoring needs a separate approved workflow.
- `read_bytes` reads regular workspace files only, rejects special files/links, and uses no-follow open where the OS exposes it. External authorized import is a later scoped feature, not a bypass argument.

## Managed projections

`update_projection(relative, data, expected_sha256=...)` is narrowly restricted to project-root `projects/<YYYYMM>/<project>/project.json` and `metadata.md`. It is not a general overwrite function. Schema, project identity, revision and state validation belong to later phases; this phase does not create fake project records.

Under the writer lock, compare the original bytes' SHA-256 with the supplied expected hash. On mismatch, leave all artifact bytes unchanged. On match, preserve the original under a unique `.history-<id>` sibling, write/fsync a new `.pending-<id>` sibling, then atomically replace only the allowlisted managed summary. History is immutable through the public service. If promotion fails, retain original/history/pending data and propagate the error; no silent cleanup or success claim. This preserves history before replacing a mutable projection as allowed by the data-model contract.

New immutable artifact writes fsync their data but may leave a partial file if writing is interrupted. Such attempts must not be treated as complete merely because a path exists. Atomic publication/DB reconciliation is a later stage's responsibility; do not use this phase to claim media validation.

## Writer coordination and limits

Each mutation exclusively creates `.workspace-write.lock` at the root, coordinating writers that use this service. An existing lock is never overwritten/removed: raise WorkspaceBusyError and request inspection. On normal exit, remove only the newly created lock if its device/inode still match. Do not automatically clear a stale lock after a crash.

This is a local trusted single-worker service, not a security sandbox against another local process changing directories/links during an operation. Cross-platform Python standard-library path checks cannot eliminate all hostile filesystem races, particularly Windows reparse swaps. The lock prevents cooperating service writers from case-collision/update races; it does not control arbitrary external editors. Keep workspace ownership trusted and no concurrent external tree mutation. Native filesystem/path-length/permission errors propagate; no fallback to an external workspace.

File fsync and same-filesystem os.replace protect normal writes/promotion; power-loss recovery across all directory metadata is not certified. Preservation tests cover injected promotion failure, not arbitrary disk/OS corruption. Backups and DB integration remain later work.

## Tests and evidence

Run with the pinned interpreter:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B -m unittest discover -s tests -v
```

Observed on macOS arm64 with CPython 3.12.15: **24 discovered, 23 passed, 1 skipped**. This includes 6 existing setup tests and 18 workspace tests. The real Windows junction test is skipped on Mac; reparse flag handling is unit-tested, but Windows and Linux support remain unverified until the same suite runs there. Symlink tests may also skip where the host disallows creating them; inspect skip reasons before claiming coverage.

T01 coverage: nested/file root discovery; missing markers; no-mutation path resolution; traversal/absolute/UNC/drive/unsafe names; case and Unicode collisions; occupied parent and protected artifact preservation; unchanged master hashes/bytes; external/internal/dangling links; independent copied workspace using the same relative paths; exclusive writer/occupied lock behavior. Managed tests cover hash conflict, preserved history, refusal of media/config replacement and injected promotion failure.

Fixtures are isolated under ignored runtime/workspace-tests/ and runtime/setup-tests/ and deliberately retained. Relocation uses a fresh copy without moving/renaming the source. Synthetic .blend/.mp4 byte payloads are guard fixtures, not production media or valid Blender files. No Blender executable, render or source asset inspection was used.

## Exit

Containment/no-clobber/managed-projection behavior passes on the current host for the documented trusted-worker model. Phase 1.2 implementation is ready for review; cross-platform test evidence is pending. Do not begin Phase 1.3 catalogs/configuration until authorized. No Skills, DB state engine, real production directories, package installations or hosted services were added.
