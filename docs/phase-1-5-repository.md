# Phase 1.5 — SQLite, artifacts and manifest projections

Implemented under explicit authorization, 2026-11-29. Standard-library sqlite3 only. No dependency installation, Phase 1.6 scheduler/state engine, production render, upload, source migration or commit/push. Tests create only isolated synthetic workspace data under ignored runtime/repository-tests/. The real workspace runtime/studio.sqlite3 has not been initialized by this implementation task.

## Database lifecycle and migration baseline

`repository.Repository(workspace, relative='runtime/studio.sqlite3', create=False, catalog=None)` opens an existing workspace-contained local DB only; explicit create=True reserves an absent file with Workspace's no-clobber write. The path must be under runtime/ and end in .sqlite3. Reject linked/unsafe database or journal/WAL/SHM paths before connecting. SQLite uses a mode=rw file URI, never implicitly creates missing databases. Existing files are never truncated, reset or replaced.

Creation applies schema version 1 and its checksum in one transaction. Every connection enables foreign keys and a 2-second busy timeout. Reopening validates user_version, ordered migration checksum/history and foreign keys. Unknown versions/checksum mismatches fail without automatic migration. Only initial schema is implemented: future upgrades require a verified backup and separately implemented migration; do not treat the existence of schema_migrations as an upgrade engine. New DBs use SQLite's normal rollback journal default; this phase does not enable or certify WAL. SQLite may create/recover its own journals during transactions; application code does not copy/delete them manually.

Repository supports context-manager close and transaction() with BEGIN IMMEDIATE/commit/rollback, including exceptions and process interruption. Nested transactions are rejected. DB locking errors propagate rather than silently skip writes or report success. File and SQLite transactions remain distinct; they cannot be made atomic together.

## Persisted foundation entities

| Table | Actual current use |
| --- | --- |
| schema_migrations | Applied baseline/checksum |
| requests | Stable request ID, label and UTC creation time |
| approvals | Append-only caller-supplied reference/plan confirmation evidence |
| projects | Request binding, immutable relative directory, current revision pointer and creation evidence IDs |
| revisions | Immutable validated snapshot payload/hash, project/parent/number |
| shots / presentations / outputs | Composite revision-scoped identity indexes with foreign keys; complete data remains in the validated snapshot |
| artifact_intents | Expected path/hash/size, revision, kind, stage key, scope/role before file creation |
| artifacts | Actual registered immutable bytes/hash/path and timestamp |
| selections | Current artifact per revision/scope-kind/scope-ID/role, not merely resolution |
| events | Append-only project audit events and sequence |
| manifest_publications | Append-only file hash/event-sequence publication receipts |

Immutable audit/payload tables have UPDATE/DELETE rejection triggers. Selections and current-revision pointers are mutable system records updated transactionally; old artifacts/revisions/events remain. This is not protection against a privileged user rewriting the DB schema and all evidence. No unused batch/jobs/worker tables were scaffolded: artifact intents provide the bookkeeping exercised here; actual queue claims, stage dependencies, cancellations/leases and live approval invalidation belong to Phase 1.6.

## Requests, creation evidence and snapshots

`create_request(label)` stores a new UUID request, not a production folder. Do not put credentials in labels/payloads.

`record_approval(request_id, gate='reference'|'plan', actor=..., bindings=...)` preserves a caller-supplied human confirmation. Each binding is a path/SHA-256 descriptor. Reference evidence binds concept/reference inputs; plan evidence binds concept/reference/plan. Files must exist within workspace and match their hashes. Actor is required. This API does not authenticate humans, decode/analyze references, prove concept originality or validate plan semantics. Those checks must be done by authorized caller/workflow stages before recording confirmation. Synthetic tests use explicitly labeled text fixtures, not real references.

`register_project(snapshot, request_id=..., reference_approval=..., plan_approval=...)` requires both confirmations from the same request/gates with matching concept/reference bindings, rechecks current input bytes, validates catalog IDs and requires initial revision 1. Variant source project/revision must already exist and match. Transaction inserts project, complete snapshot/normalized identity indexes, current pointer and audit event together; no project directory is created before validation/commit. Missing evidence or invalid relationships roll back everything. No fake scenes/metadata/media are generated.

`snapshot(project_id, revision_id=None)` validates stored payload hash and reconstructs ProjectSnapshot; omitted revision selects the DB pointer. `add_revision(snapshot)` checks known catalog references, adjacent parent/number and immutable project identity via Phase 1.4 comparison, then commits immutable snapshot/identity rows, pointer and event. It does not execute the impact report, grant new approvals or carry old selections to the new revision. Initial evidence remains explicitly named creation evidence, not current approval of changed content.

## Artifact write and recovery protocol

1. `begin_artifact(project_id, revision_id=..., kind=..., relative=..., expected_sha256=..., expected_bytes=..., stage_key=..., scope_kind=..., scope_id=..., role=...)`: verify known project/revision and scope ownership. Destination must be within that project, absent, safe and not managed project.json. Expected SHA-256/size and stage key are recorded before writing. Stage key is supplied by the caller; deriving production-specific keys is later workflow work. Unknown occupied files are not silently adopted.
2. `write_artifact(intent_id, bytes)` checks payload hash/size and writes exclusively through Workspace. It then calls finalize_artifact. In-memory bytes are convenient foundation input; large actual renderer outputs can be written to the recorded absent destination under authorized output guards and finalized separately. Import adapters/streaming producers are not implemented here.
3. `finalize_artifact(intent_id)` streams the actual file's SHA-256/size, compares with known intent and commits artifact registration, selection and audit event in one transaction. On retry of an already registered intent it verifies bytes again and returns the original ID without duplicate events or overriding a newer selection. This is storage completion, not visual/technical production validation.
4. If file creation succeeded but the DB transaction did not, the file is preserved and unselected. Explicit finalize after restart can adopt only that known matching intent. Missing, partial, changed or wrong-hash files are never reused/replaced. Use a newly allocated intent/path for a failed render retry after reviewing its state.

`artifact_status` is read-only: missing, ready_to_reconcile, mismatched, registered_verified, registered_missing or registered_changed. It never infers human approval, loop validity or encoding success. SQLite rows never make changed bytes trustworthy. File fingerprints stream in 1 MiB blocks and require regular files; Workspace containment/link protections apply. As in Phase 1.2, this assumes a trusted local workspace without hostile external tree mutation during operations.

Selection scope distinguishes output UUIDs, so HD/4K are independent even with the same final role. Selecting a retry retains all old artifacts and audit history. Historical revisions can receive their own artifacts without moving the current revision pointer. Unknown/unregistered files remain untouched; this phase reports occupied destinations on allocation rather than recursively importing/scanning arbitrary files.

## Manifest as committed projection

`manifest(project_id)` obtains a consistent SQLite read snapshot: selected current hierarchy, creation evidence IDs, committed event sequence, registered artifact inventory plus present file-integrity statuses, current revision selections, and explicit foundation_registered / production_validation=not_performed flags. No absent concept/scene/validation fields are fabricated as successful. The production manifest requirements in data-model.md remain the target for later stages; this foundation projection is intentionally not a stock-ready package.

`publish_manifest(project_id)` serializes that snapshot to project-root project.json. First write is exclusive. Updating a known previous publication uses Workspace's hash-checked managed replacement with immutable history/pending attempt retention. An unknown or externally edited manifest is preserved and blocks replacement unless the caller supplies an explicitly reviewed expected_existing_sha256. Matching desired file bytes can be recognized after a crash before the publication receipt was committed. DB remains authoritative; project.json never drives state or recreates approvals.

A DB commit followed by projection failure leaves durable rows; regenerate with publish_manifest. If replacement fails, old projection/history/pending files survive and the next attempt can retry against the known original. Publication receipt records the event sequence projected. Concurrent later DB changes can make it stale; do not assume a returned path is forever current. `manifest_status` reports missing/current/stale/unrecognized without modifying files. Readers should inspect freshness and artifact statuses before acting. File checks are observations, not a simultaneous cross-filesystem snapshot against arbitrary outside editors.

## Validation and evidence

Run pinned Python: `-B -m unittest discover -s tests -v`, per [setup](setup.md).

macOS arm64/CPython 3.12.15: **101 discovered, 100 passed, 1 Windows junction test skipped**. Includes 27 new repository tests plus the previous 74. No third-party package installation occurred. All DBs and synthetic files are retained under isolated ignored fixtures; no actual production .blend/video/reference was supplied or processed.

Coverage includes explicit create/reopen/no-clobber, schema refusal/checksum mismatch, foreign keys, rollback/nested transactions, missing/mismatched/stale creation evidence, immutable audit rows, snapshot history/reopen, variant lineage and interrupted multi-row project registration. Artifact tests cover planned/missing/partial/changed bytes, selection/history and HD/4K scopes, failure after file write, error after DB row insertion, real subprocess os._exit during transaction and restart reconciliation. Manifest tests cover DB-commit-before-projection failure, managed replacement failure/history retention, unknown manual edits, existing bytes before receipt, and read-only freshness. SQLite lock contention and unsafe sidecar links are rejected.

Known limits: only this Mac was executed; Windows/Linux need actual runs. Baseline migration only, no backup/restore orchestration yet (Phase 1.8), no WAL certification, no hostile-local-process sandbox, no renderer/file-format validation, no authenticated approval UI, no stage scheduler/state-transition engine. Stop before Phase 1.6.
