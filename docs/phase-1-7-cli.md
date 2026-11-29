# Phase 1.7 — foundation CLI and stock-video-studio Skill

Implemented under explicit user authorization, 2026-11-29. Standard library only; no pip/uv package installation, production executable, Phase 1.8 backup orchestration or Git commit/push. This is the operator surface for existing guarded foundation services, not a video generator.

## Running from a checkout

With the selected Python 3.12.15 already available:

```text
python -B scripts/studio.py doctor
python -B scripts/studio.py config validate
python -B scripts/studio.py catalog list --dimension categories
python -B scripts/studio.py status
```

Here python means the selected interpreter, not macOS's default python3. Offline uv alternative, when uv and that interpreter already exist:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/studio.py doctor
```

The thin scripts/studio.py launcher adds this checkout's src/ and invokes the bootstrap, then the package CLI. No editable install, build backend, pyproject or pip is required. Module entry `python -B -m stock_video_studio` is also available if src is already on sys.path. Minimal bootstrap checks .python-version before importing the app, so an old interpreter reports a structured requirement rather than annotation/import tracebacks. Actual /usr/bin/python3 3.9.6 rejection was checked on this Mac.

By default workspace is discovered from the loaded checkout/module path, not an arbitrary shell cwd. From another folder use an absolute launcher and `--workspace <root>` to select a validated target checkout. Global --workspace and --database options must precede the command. No machine root or executable location is hardcoded in the application. --database defaults to runtime/studio.sqlite3 and always passes Repository.database_path/Workspace guards, even when it does not exist.

## Command contract

| Route | Behavior |
| --- | --- |
| doctor [--settings file] [--local file] | Read-only shared environment inventory, config/catalog/seed validation, PATH or configured-file tool discovery; no tool execution/version probe/GPU test |
| config validate [--settings file] [--local file] | Existing config service precedence/types/hash provenance; prints only selected portable baseline and source hashes, not raw local values |
| catalog list [--dimension name] [--catalog relative-file] | Existing Catalog validators and public entries API, retaining draft/retired status |
| status [--project uuid] | Read-only committed DB summary/snapshot/freshness; absent valid DB reports initialized=false without creating it |
| history [--project uuid] [--limit 1..100] | Read-only newest audit summaries; no raw payload/claim capabilities |
| init [--workflow --quiesced] | Exclusive absent foundation DB creation; optional explicit backed-up workflow migration; rejects occupied paths |
| workflow migrate --quiesced | Existing explicit schema-1→2 migration, requiring caller-confirmed stopped writers and retaining migration backup |
| jobs show uuid | Read-only job summary, without claim token/process identity/specification payload |
| jobs cancel uuid --actor alias --reason text | Existing Workflow.cancel; running cancellation stays pending until worker acknowledgment/recovery |
| jobs resume uuid --actor alias | Existing Workflow.resume; same stale-input/invalidated/running and cached-result guards |
| manifest status project-uuid | Read-only existing manifest freshness service |
| manifest publish project-uuid | Existing committed projection publication; never overrides unknown edits or supplies a bypass hash |

CLI deliberately does not expose raw SQL, claim/finish/check insertion, arbitrary approval creation, process-death assertions, project creation bypasses or force replacement. It also has no generation/render/convert/metadata production/upload/submit commands. Worker/executor APIs remain service-level contracts for later authorized adapters, not dummy operator commands. Unknown routes fail before execution.

## Services and read-only guarantees

cli.dispatch calls Workspace, shared environment.inspect, load_config, Catalog, Repository and Workflow. It does not reimplement path containment, state transitions or byte-preservation guards. Small Repository.summary/history methods centralize committed read queries and payload redaction. Catalog.entries exposes validated entries without CLI access to mutable internal indexes. The portable setup helper reuses environment.inspect too.

Repository now supports read_only=True using SQLite mode=ro and rejects create=True in that mode. Status/history/job-show/manifest-status use it; explicit mutations use normal mode=rw. Existing journals/sidecar checks and schema checks still apply. If a database requires a recovery write that read-only SQLite cannot perform, fail visibly rather than silently create/migrate/repair it. Foundation read-only commands never initialize a missing DB. A status result is an observation, not a resource reservation.

Doctor regards missing Blender/FFmpeg as later-stage missing capabilities, not a reason to install or fail the foundation. Foundation ready requires pinned interpreter, SQLite backup API, valid config/catalog/seed and observed workspace write permission. That permission check is not an actual write probe. Configured executables are checked as existing files/command paths, not launched; presence is not proof of valid executable/build/renderer readiness. production_ready remains false. Invalid config makes doctor report contracts_valid=false; config validate supplies a separate safe rejection.

## Output and errors

Success JSON goes to stdout: ok=true, result=.... Doctor capability failures use ok=false with the capability result on stdout and exit 1. Contract/OS/SQLite/usage failures use ok=false plus a redacted error code/message on stderr; usage exits 2, operational/contract failures exit 1. --help is argparse help text and exits 0 on the pinned interpreter. No caught failure prints a traceback or raw supplied argument/config value. Programming defects are not silently disguised as successful responses.

History excludes event payloads entirely because those can contain claim tokens/caller text. Job show exposes only whitelisted fields. Configuration does not echo executable override values; doctor intentionally reports discovered executable locations for capability review. Callers must never put real credentials into actor/reason/labels or file paths. The service is local trusted operation, not user authentication or a security boundary against editing repository code/DB.

## Project Skill

`.agents/skills/stock-video-studio/SKILL.md` is the project-local primary entry. It routes natural-language foundation intents to the commands above, references the existing architecture/metadata contracts and requires the same authorizations/guards. It preserves previous user authorization, does not demand redundant permission, and distinguishes read-only inspection from explicit init/migrate/cancel/resume/publish.

Requests for unimplemented production features must be reported as blocked on the missing executor/approved phase, never implemented as fake files or success flags. The other eight Skills remain planned; no placeholder specialist packages or changes to installed/global/plugin Skills were made. File presence does not prove this already-running Codex session has dynamically loaded the new Skill; actual host discovery is not tested here.

The installed skill-creator guidance was used. Its bundled quick_validate.py could not run because PyYAML is absent in both checked interpreters; the attempt failed at import and no package was installed. A standard-library restricted frontmatter check verified the actual two plain scalar fields (name/description), allowed naming/length, absence of TODO scaffolding and balanced fences, plus all local reference paths. This is not claimed as a full YAML parser or a passed bundled validator. Routing was reviewed against actual CLI help and exercised commands; behavioral success/failure/guard paths are tested through the CLI. No independent subagent or native host Skill-discovery test was performed.

## Verification

Pinned Python 3.12.15 on macOS arm64: **149 discovered, 148 passed, 1 Windows junction test skipped**. Includes 14 CLI cases and the previous 135 tests. CLI cases cover read-only doctor and missing tools, wrong interpreter, strict config/catalog calls, configured tool discovery without launch, no implicit DB creation, path escape rejection, read-only SQLite write denial, safe status/history, no-clobber init, explicit migration/backups, cancel/resume same guards, unknown manifest preservation, redacted errors, source launcher outside cwd and bootstrap rejection before app import.

On the actual checkout: doctor reported foundation_ready=true/production_ready=false, config validate passed, status reported initialized=false; runtime/studio.sqlite3 remains absent. Windows/Linux actual execution remains pending. Existing tests retain isolated DB/venv/artifact fixtures under ignored runtime/; no actual media engine or dependency installer ran.

Phase 1.7 is ready for review. Stop before Phase 1.8 general backup/restore and final acceptance work. Per-migration backups above are reused existing safeguards, not implementation of that next phase.

## Subsequent Phase 1.8 extension

The historical results above describe the Phase 1.7 delivery. Explicitly authorized [Phase 1.8](phase-1-8-backup.md) adds backup create/verify/restore and git-audit through the same service boundary; see the current [acceptance report](phase-1-acceptance.md). Phase 2 remains unstarted.
