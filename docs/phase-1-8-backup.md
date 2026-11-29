# Phase 1.8 — local backup and isolated restore

Implemented under explicit authorization, 2026-11-29 (Asia/Bangkok). Python 3.12.15 standard library only. No dependencies installed, live production DB initialized, asset migration, Git LFS configuration, commit/push or Phase 2 work.

## Operator commands

Use the pinned interpreter as `python` below; commands run from the detected checkout. Existing offline setup guidance remains in [setup](setup.md). Global workspace/database arguments precede the command.

```text
python -B scripts/studio.py git-audit
python -B scripts/studio.py backup create --quiesced
python -B scripts/studio.py backup verify runtime/backups/<id>
python -B scripts/studio.py backup restore runtime/backups/<id> --destination runtime/restores/<new-id>
```

Stop workers and external writers, including Blender/save/encode processes, before asserting `--quiesced`. A workspace writer lock coordinates these services; it cannot stop unrelated applications. The backup service also holds a SQLite BEGIN IMMEDIATE transaction and rejects every running claim, including expired or cancellation-pending claims. An expired lease is not evidence a process stopped: use existing process-probe recovery first. A queued/cancelled/interrupted job stays in its original state during restore.

Full backup requires an existing database (default runtime/studio.sqlite3), with verified schema 1 or 2 (schema 3 is also supported by the subsequent Phase 2 intake extension). Missing DB is an error; neither backup nor restore initializes/migrates one implicitly. For a checkout that has no production DB, explicitly request:

```text
python -B scripts/studio.py backup create --source-only --quiesced
```

This is a file/history snapshot without database state, not a full production recovery. It may include local projects/assets if present. `--id <id>` optionally selects a unique lowercase snapshot identity; otherwise a UUID is used. Never reuse an occupied identity, including a partial or empty directory.

## Included data and consistency

The manifest records portable relative paths, SHA-256 and byte counts. Included roots are .agents, docs, config, catalog, styles, templates, assets, prompts, projects, src, platforms, scripts and tests, plus regular root files. runtime/intake, runtime/logs, runtime/jobs and DB-referenced artifact/input files are included. Registered artifacts must match their recorded hashes/lengths; creation approval and all stored job input hashes must match. This deliberately rejects inconsistent or changed historical evidence rather than silently omitting it. Unknown additional root directories are outside this allowlist unless a DB reference requires a file; extend the policy explicitly when introducing a new root.

Git-ignored originals, masters, textures, videos, project caches and submission records are included by this backup policy. Git exclusion is not backup exclusion. Files are copied as bytes without opening Blender or executing embedded content. Unresolved LFS pointers are rejected; actual binary objects must be available. No original master is modified.

SQLite is captured using its online backup API from a separate reader while the application holds the writer transaction. Live DB bytes, journal/WAL/SHM sidecars are never copied as ordinary files. The output is normalized to DELETE journal mode and checked for integrity, foreign keys, supported schema and event sequence. Tests exercise both default journal mode and a WAL source; this does not change the default deployment journal policy.

File membership and hashes are checked before, during and after capture. All external writers must remain stopped through completion; this is a trusted local maintenance operation, not an atomic filesystem snapshot or a hostile-process sandbox. No database row/event is added solely to record a backup. Backup receipts/manifests supply separate recovery evidence.

If this checkout has commits, Git creates a local `--all` history bundle; raw .git, hooks, credential helpers and remote configuration are not copied. The manifest records HEAD and whether the working tree was dirty. Included working files can contain uncommitted changes; their hashes, not HEAD, describe those bytes. No repository/network push occurs. A Git failure blocks completion; unborn/non-repository fixtures are explicitly identified.

## Omissions and retained attempts

Excluded: .git, existing backups/restores/migrations and test-fixture runtime directories, environments/caches, OS/control files, known credential filenames/key formats, .env files, config/local.* and config/*.local.*, Python bytecode and ordinary database/sidecar files. JSON config containing recognized literal credential fields is omitted. Omission reasons appear in manifest.json. Required DB evidence that would be excluded blocks backup.

These are conservative path rules and limited JSON-field checks, not a general content/history secret scanner. Do not place secrets in ordinary source/assets, logs or committed history. A history bundle preserves commits, including any historical content; current Git audit does not certify history free of secrets. Authorized external source assets remain outside the snapshot until verified copies enter the workspace. Provider credentials, installed tools and environments must be provisioned separately on another machine.

A new snapshot has ATTEMPT.json; COMPLETE.json is written last and binds the manifest hash. Incomplete/corrupt attempts are never accepted by verify/restore. Failures preserve partial files; there is no cleanup, prune or overwrite command. SHA-256 detects mismatches but receipts are not authenticated signatures against intentional tampering. Keep sufficient local free space; an exhausted disk fails and retains its partial attempt.

## Recovery rehearsal and handoff

Restore first verifies receipt, member paths/hashes, DB relationships and evidence against the saved catalog, independently of current source catalog contents. It then exclusively creates a new runtime/restores/<id> workspace, copies members, checks their hashes again and reopens the restored database/artifacts. No merge into the current workspace or external destination is supported. An interrupted destination remains occupied; use a new identity for a later attempt.

On success, runtime/restore-review.json records review_required=true and resume_allowed=false. No claims, approvals, cancellations, process probes or resume actions run during restore. This file is an advisory handoff record, not a new authenticated approval gate: existing Workflow APIs still require their normal explicit operator actions and checks. There is no scheduler or unattended worker in Phase 1. Before using a restored workspace, inspect the successful receipt, verify the toolchain and credentials on that host, confirm original workers are stopped and review any queued/interrupted/cancelled work. Do not invoke job resume automatically.

Git history is saved at runtime/restore-information/git-history.bundle; restore does not run git init/clone/checkout, copy a remote or replace files. Inspect `git bundle verify` / `git bundle list-heads` within an existing repository when needed. Reattaching working files/history or moving the recovered workspace into service is a separate operator action; no migration or overwrite is implied by this rehearsal.

Local snapshots share the source disk and are not offsite/3-2-1 disaster recovery. External destinations, retention deletion, encryption/transport strategy and production recovery timing remain unapproved/unmeasured. Preserve source assets and workspace until recovery is separately reviewed.

## Git exclusion audit

`git-audit` reads the actual index and working tree without staging or changing Git config. It flags tracked runtime/projects/submission records, known secrets/local settings, production binaries, missing tracked files, NUL-containing binaries and files over a conservative 10 MiB review threshold. That threshold is local review policy, not a platform upload limit. It also checks 23 representative ignored/trackable paths with git check-ignore --no-index; failures return exit code 1.

The updated .gitignore adds the workspace lock, all unreviewed assets/intake, SQLite journal variants and case-independent Blender/video extensions. Existing rules keep runtime/projects/credentials/environments out of Git, while code/docs/config/catalogs/prompts/scripts/tests and .agents/skills remain eligible. Ignore rules do not untrack already indexed files. Git LFS remains unconfigured pending approval; audit does not promise every binary format or arbitrary secret is recognized.

See [Phase 1 acceptance](phase-1-acceptance.md) for executed evidence and remaining limits.

## Subsequent Phase 2 extension

[Phase 2](phase-2-concepts-references.md) extends snapshots to schema 3, including hash/length checks for every registered intake file and retained request/review history. Restore continues to avoid provider calls and automatic resume. Historical Phase 1.8 test counts remain in its acceptance report.
