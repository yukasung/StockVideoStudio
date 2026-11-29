---
name: stock-video-studio
description: Coordinate StockVideoStudio requests through its guarded foundation CLI, including capability checks, configuration/catalog inspection, project/job status and explicitly authorized maintenance. Use as the primary entry point for StockVideoStudio animation operations; production executors are not implemented yet.
---

# StockVideoStudio

Read workspace AGENTS.md and [current CLI contract](../../../docs/phase-1-7-cli.md) and [backup/recovery contract](../../../docs/phase-1-8-backup.md) before operating. Locate the actual checkout; never assume a Mac path or D: drive. Use the pinned Python from .python-version. If missing, report the requirement; do not install or trigger interpreter/package downloads without authorization.

Invoke `python -B scripts/studio.py` with the selected interpreter. From another directory use an absolute launcher path and explicit `--workspace <root>`. With an already installed uv and interpreter, the offline equivalent is:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/studio.py doctor
```

The current capability is foundation operations only:

| Intent | CLI route |
| --- | --- |
| Check machine/tools | `doctor` (optional `--settings <relative-json>` / `--local <relative-json>`) |
| Validate configuration | `config validate` with optional settings/local paths |
| Inspect categories/styles/techniques/motions | `catalog list --dimension <dimension>` |
| Inspect database/project | `status` or `status --project <uuid>` |
| Inspect audit summary | `history --project <uuid> --limit 20` |
| Inspect a job | `jobs show <uuid>` |
| Cancel or resume a specific job | `jobs cancel <uuid> --actor <alias> --reason <text>` / `jobs resume <uuid> --actor <alias>` |
| Inspect/publish projection | `manifest status <project-uuid>` / `manifest publish <project-uuid>` |
| Explicitly create absent DB | `init` |
| Explicitly create DB + workflow schema | `init --workflow --quiesced` |
| Explicit maintenance upgrade | `workflow migrate --quiesced` |
| Inspect Git tracking/exclusions | `git-audit` |
| Explicit local snapshot | `backup create --quiesced` (only use `--source-only` when DB omission is intended) |
| Verify snapshot | `backup verify runtime/backups/<id>` |
| Rehearse isolated recovery | `backup restore runtime/backups/<id> --destination runtime/restores/<new-id>` |

Global `--workspace` and `--database` options precede the command. JSON success/error and exit status are authoritative; do not infer success from a filename. Use read-only operations freely within the request. For mutating operations, act only within the user's authorized scope; existing authorization persists, so do not ask again unnecessarily. `--quiesced` asserts writers actually stopped, not a shortcut to silence an error.

Do not write ad-hoc Python/SQL to bypass a rejected guard, mark a job successful, fabricate a decision, clear a lock, replace occupied media or change the database schema. A running cancellation remains pending until the worker stops and acknowledges it. Resume can require inputs/approvals; do not auto-resume cancelled work or claim a process is dead from a timeout alone. The CLI deliberately does not expose claim/check/finish/approval fabrication to the operator surface.

For requests to generate images/scenes, preview/render/convert videos, produce final metadata, promote Masters, upload or submit, explain which executor/review capability is absent. Do not create dummy files or simulate success. The remaining eight production Skills are planned, not installed specialists to invoke. Introduce them only in their approved phases, using [skill boundaries](../../../docs/architecture.md).

Use [metadata/Master rules](../../../docs/metadata.md) when reviewing vocabulary: seeds and Gemini input are unapproved, candidates require actual-video relevance, Title/Description/Keywords require human review of exact English text/order. No automatic stock submission. Reference/source .blend inspection remains deferred before Phase 3; foundation work does not authorize it.

Report the observed outcome, blocked prerequisite and next permitted action in the user's language. Never echo secrets, claim tokens or raw audit payloads. Backup requires stopped external writers, even with --quiesced. Full mode requires an existing DB; never substitute source-only silently. Restore only to a fresh ignored recovery workspace, preserve partial attempts, report the recovery-review record and never automatically resume jobs. Local snapshots are not offsite protection. No global/plugin Skill changes, production cleanup, package installation, Git commit/push, unattended resume or Phase 2 work is implied by using this Skill.
