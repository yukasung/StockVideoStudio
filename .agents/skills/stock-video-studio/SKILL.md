---
name: stock-video-studio
description: Coordinate StockVideoStudio requests through its guarded foundation CLI, including concept/reference intake, guarded template/scene assembly, capability checks, configuration/catalog inspection, project/job status and explicitly authorized maintenance. Use as the primary entry point for StockVideoStudio animation operations; Preview/final-render executors are not implemented yet.
---

# StockVideoStudio

Read workspace AGENTS.md and [current CLI contract](../../../docs/phase-1-7-cli.md) and [backup/recovery contract](../../../docs/phase-1-8-backup.md) before operating. Locate the actual checkout; never assume a Mac path or D: drive. Use the pinned Python from .python-version. If missing, report the requirement; do not install or trigger interpreter/package downloads without authorization.

Invoke `python -B scripts/studio.py` with the selected interpreter. From another directory use an absolute launcher path and explicit `--workspace <root>`. With an already installed uv and interpreter, the offline equivalent is:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/studio.py doctor
```

Current capabilities include the foundation, Phase 2 concept/reference intake and Phase 3 Template/Scene services. Read [Phase 3 contracts](../../../docs/phase-3-templates-scenes.md) before template/scene work. Actual Blender/Tunnel acceptance remains blocked until tools, confirmed Reference and source assets exist. Read [Phase 2 contracts](../../../docs/phase-2-concepts-references.md) for payloads, explicit migration and review procedures. The actual production reference remains waiting; capability tests do not authorize approving real content.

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
| Explicit schema-2→3 intake upgrade | `intake migrate --quiesced` |
| Pre-project request | `request create --label <text>` / `request show <uuid>` / `request history <uuid>` |
| Record concept proposal | `concept propose <request> --file <relative-json>` |
| Inspect/confirm novelty or variant review | `concept binding <concept>` / `concept review <concept> --decision <proceed-or-rejected> --actor <alias> --reason <text> --binding <hash>` |
| Save recipe-based prompt/handoff | `reference prompt <concept>` (optional `--provider <relative-json>`) |
| Copy/import actual image | `reference import <prompt> --source <path> --provenance <relative-json>` (explicit external source needs `--allow-external-source`) |
| Inspect/analyze reference | `reference inspect <candidate>` / `reference analyze <candidate> --file <relative-json>` |
| Confirm/reject exact reviewed packet | `reference review <candidate> --decision <approved-or-rejected> --actor <alias> --reason <text> --binding <hash>` |
| Phase 3 readiness / explicit probe | `blender readiness` / `blender probe --executable <path-or-command>` |
| Copy declared source bundle | `template import --source-root <path> --inventory <relative-json>` (external read requires `--allow-external-source`) |
| Inspect / review / publish immutable template | `template inspect`, `template binding`, `template promote` per Phase 3 contract |
| Consolidated plan and guarded allocation | `scene-plan propose`, `binding`, `approve`, `allocate` per Phase 3 contract |
| Assemble one approved scene job | `scene build <job-uuid>` (optional `--executable <path-or-command>`) |
| Inspect Git tracking/exclusions | `git-audit` |
| Explicit local snapshot | `backup create --quiesced` (only use `--source-only` when DB omission is intended) |
| Verify snapshot | `backup verify runtime/backups/<id>` |
| Rehearse isolated recovery | `backup restore runtime/backups/<id> --destination runtime/restores/<new-id>` |

Global `--workspace` and `--database` options precede the command. JSON success/error and exit status are authoritative; do not infer success from a filename. Use read-only operations freely within the request. For mutating operations, act only within the user's authorized scope; existing authorization persists, so do not ask again unnecessarily. `--quiesced` asserts writers actually stopped, not a shortcut to silence an error.

Do not write ad-hoc Python/SQL to bypass a rejected guard, mark a job successful, fabricate a decision, clear a lock, replace occupied media or change the database schema. A running cancellation remains pending until the worker stops and acknowledges it. Resume can require inputs/approvals; do not auto-resume cancelled work or claim a process is dead from a timeout alone. The CLI deliberately does not expose claim/check/finish/approval fabrication to the operator surface.

For image requests, use the explicit Phase 2 provider handoff and import/review contracts; do not claim a prompt generated an image. Use [blender-director](../blender-director/SKILL.md) for Template/Scene proposals and technical evidence. For Preview/final-render/convert, final metadata, upload or submit requests, explain which executor/review capability is absent. Library promotion and combined plan approval require explicit content/binding confirmation, separate from implementation authorization. Do not create dummy files or simulate success. Use [stock-video-director](../stock-video-director/SKILL.md) for concept proposals and [stock-video-reference-designer](../stock-video-reference-designer/SKILL.md) for prompt/analysis handoffs. Five later production Skills remain planned. Specialist proposals do not authorize reviews, claims or production. Introduce later Skills only in their approved phases, using [skill boundaries](../../../docs/architecture.md).

Use [metadata/Master rules](../../../docs/metadata.md) when reviewing vocabulary: seeds and Gemini input are unapproved, candidates require actual-video relevance, Title/Description/Keywords require human review of exact English text/order. No automatic stock submission. Source .blend inspection now uses the Phase 3 read-only intake/inspection contract when actual paths are supplied. No master or actual Reference is assumed available.

Report the observed outcome, blocked prerequisite and next permitted action in the user's language. Never echo secrets, claim tokens or raw audit payloads. Backup requires stopped external writers, even with --quiesced. Full mode requires an existing DB; never substitute source-only silently. Restore only to a fresh ignored recovery workspace, preserve partial attempts, report the recovery-review record and never automatically resume jobs. Local snapshots are not offsite protection. No global/plugin Skill changes, production cleanup, package installation, Git commit/push, unattended resume or Phase 4 work is implied by using this Skill.

Concept/reference review commands record trusted local human decisions; never invoke them merely because implementation or tests were authorized. Show the actual image/evidence and exact binding first. Missing, rejected, stale, unsupported or unresolved references remain blocked, even if a caller supplied old foundation approval rows. Schema 1/2 remains backward compatible for historical foundation operations; Phase 2 and future Blender executors require schema 3 intake verification.
