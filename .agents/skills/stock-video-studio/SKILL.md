---
name: stock-video-studio
description: Coordinate StockVideoStudio through guarded services for concept/reference, Blender scenes, Preview/render delivery, metadata/local preparation, bounded batches and local Adobe Stock preparation for manual website upload without CSV. Use as the primary animation entry point; actual production and submission retain their own gates.
---

## Project routing

Read the [Skill routing map](../../../docs/skill-routing.md). `stock-video-studio` remains the only entry point; this core Skill retains its existing responsibility and approval boundaries. Select one primary technical reference for each needed concern. Consult secondary references only for a named gap/comparison; style references are conditional and reserve references are outside the default MVP route. No auxiliary Skill claims jobs or creates approvals. MCP-only and Manual Upload through the website one file at a time, **no CSV**, remain mandatory.


# StockVideoStudio

**Current Blender transport: MCP required.** Read [Blender MCP decision](../../../docs/blender-mcp.md). Steps 1–4 implement contracts/fake transport, read-only SDK capture, and injected typed Scene/still integration behind job/path/hash/approval guards. Project-local typed bridge source/offline tests exist, but it is not installed/configured/accepted; the connected MCP for Blender 2.4.0 server does not implement those tools and broad execute-code is deliberately excluded, so actual mutation remains blocked. Existing CLI production recipes below are historical; do not run their Blender processes or call execute_code independently. Missing accepted typed bridge runtime blocks Blender work with no CLI/UI fallback; Manual Upload remains unchanged.


Read workspace AGENTS.md and [current CLI contract](../../../docs/phase-1-7-cli.md) and [backup/recovery contract](../../../docs/phase-1-8-backup.md) before operating. Locate the actual checkout; never assume a Mac path or D: drive. Use the pinned Python from .python-version. If missing, report the requirement; do not install or trigger interpreter/package downloads without authorization.

Invoke `python -B scripts/studio.py` with the selected interpreter. From another directory use an absolute launcher path and explicit `--workspace <root>`. With an already installed uv and interpreter, the offline equivalent is:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/studio.py doctor
```

Current capabilities include the foundation, Phase 2 concept/reference intake, Phase 3 Template/Scene services and [Phase 4 Preview package/review services](../../../docs/phase-4-previews.md), plus [Phase 5 delivery](../../../docs/phase-5-render-delivery.md), [metadata/preparation](../../../docs/phase-6-metadata-preparation.md), [batch/expansion](../../../docs/phase-7-batches-expansion.md) and [Adobe upload assistance](../../../docs/phase-8-adobe-upload.md). The user postponed actual Blender work and authorized Phase 4 system/tests first; this does not waive Scene prerequisites or real acceptance. Read [Phase 3 contracts](../../../docs/phase-3-templates-scenes.md) before template/scene work. Actual Blender/Tunnel acceptance remains blocked until tools, confirmed Reference and source assets exist. Read [Phase 2 contracts](../../../docs/phase-2-concepts-references.md) for payloads, explicit migration and review procedures. The actual production reference remains waiting; capability tests do not authorize approving real content.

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
| Offline MCP adapter readiness | `blender mcp-readiness`; reports not-configured without starting transport and never accepts fixture evidence as production-ready |
| Explicit live MCP inspection | `blender mcp-inspect`; starts the pinned SDK stdio server, validates exact schemas, calls only status/Scene and reports `production_ready=false` |
| Typed Scene/still readiness | `blender mcp-scene-readiness`; starts no transport and reports blocked until the reviewed typed bridge exists |
| Copy declared source bundle | `template import --source-root <path> --inventory <relative-json>` (external read requires `--allow-external-source`) |
| Inspect / review / publish immutable template | `template inspect`, `template binding`, `template promote` per Phase 3 contract |
| Consolidated plan and guarded allocation | `scene-plan propose`, `binding`, `approve`, `allocate` per Phase 3 contract |
| Assemble one approved scene job | `scene build <job-uuid>` (optional `--executable <path-or-command>`) |
| Phase 4 readiness / metric calibration | `preview readiness` / `preview profile propose`, `binding`, `approve` per Phase 4 contract |
| Request a Preview / supply existing media | `preview request` / `preview publish` per Phase 4 contract; use `--require-still-gate` for the typed MCP still-before-motion contract; live generation remains blocked until the bridge exists |
| Inspect / confirm exact Preview | `preview inspect`, `status`, `review`; only explicit human confirmation permits completion |
| Recover recorded approval completion | `preview complete <job-uuid>`; never infer approval from file presence |
| Phase 5 profiles/sample/authorization | `render profile-create`, `profile-select`, `sample-request`, `request`, `authorization`, `authorize` per delivery contract |
| Render / inspect / review native and HD | `render run`, `inventory`, `inspect`, `review`, `convert-request`, `complete`; no fixture CLI mode |
| Metadata drafts / exact English review | `metadata request`, `build`, `inspect`, `review`, `complete`, `hold`, `overview`; see Phase 6 payloads |
| Metadata reuse / local preparation | `metadata rebind`, `impacts`, scoped preference proposals/approval, `profile-create`, `prepare`; no network |
| Bounded batches / expansion evidence | `batch create`, `step`, `next`, `run-one`, member cancel/resume/retry; `expansion readiness`, `propose`, `approve` |
| Manual website upload package / copy-ready metadata | `upload readiness`, `prepare`, `inspect`, `status`, `record-status`; no CSV generation, account/client or network action |
| Record human platform results | `upload record-status` records evidence only; no submit command exists |
| Inspect Git tracking/exclusions | `git-audit` |
| Explicit local snapshot | `backup create --quiesced` (only use `--source-only` when DB omission is intended) |
| Verify snapshot | `backup verify runtime/backups/<id>` |
| Rehearse isolated recovery | `backup restore runtime/backups/<id> --destination runtime/restores/<new-id>` |

Global `--workspace` and `--database` options precede the command. JSON success/error and exit status are authoritative; do not infer success from a filename. Use read-only operations freely within the request. For mutating operations, act only within the user's authorized scope; existing authorization persists, so do not ask again unnecessarily. `--quiesced` asserts writers actually stopped, not a shortcut to silence an error.

Do not write ad-hoc Python/SQL to bypass a rejected guard, mark a job successful, fabricate a decision, clear a lock, replace occupied media or change the database schema. A running cancellation remains pending until the worker stops and acknowledges it. Resume can require inputs/approvals; do not auto-resume cancelled work or claim a process is dead from a timeout alone. The CLI deliberately does not expose claim/check/finish/approval fabrication to the operator surface.

For image requests, use the explicit Phase 2 provider handoff and import/review contracts; do not claim a prompt generated an image. Use [blender-director](../blender-director/SKILL.md) for Template/Scene proposals and technical evidence. Use [stock-video-renderer](../stock-video-renderer/SKILL.md) for Preview handoff and [stock-video-validator](../stock-video-validator/SKILL.md) for quality review. Preview packages require actual supplied media/tools; generation still waits for deferred Blender work. For final rendering and conversion use the Phase 5 guards and [stock-video-converter](../stock-video-converter/SKILL.md); real media still needs its prerequisites and human reviews. Use [stock-video-metadata](../stock-video-metadata/SKILL.md) for actual-video English text/Masters review and [stock-video-publisher](../stock-video-publisher/SKILL.md) for local preparation for the user to upload manually. No automated submission executor exists. Library promotion and combined plan approval require explicit content/binding confirmation, separate from implementation authorization. Do not create dummy files or simulate success. Use [stock-video-director](../stock-video-director/SKILL.md) for concept proposals and [stock-video-reference-designer](../stock-video-reference-designer/SKILL.md) for prompt/analysis handoffs. All nine core project Skills now exist; actual production/remote acceptance remains pending. Specialist proposals do not authorize reviews, claims or production. Introduce later Skills only in their approved phases, using [skill boundaries](../../../docs/architecture.md).

Use [metadata/Master rules](../../../docs/metadata.md) when reviewing vocabulary: seeds and Gemini input are unapproved, candidates require actual-video relevance, Title/Description/Keywords require human review of exact English text/order. No automatic stock submission. Source .blend inspection now uses the Phase 3 read-only intake/inspection contract when actual paths are supplied. No master or actual Reference is assumed available.

Report the observed outcome, blocked prerequisite and next permitted action in the user's language. Never echo secrets, claim tokens or raw audit payloads. Backup requires stopped external writers, even with --quiesced. Full mode requires an existing DB; never substitute source-only silently. Restore only to a fresh ignored recovery workspace, preserve partial attempts, report the recovery-review record and never automatically resume jobs. Local snapshots are not offsite protection. No global/plugin Skill changes, production cleanup, package installation, Git commit/push, unattended resume, actual production, account connection or upload is implied by using this Skill.

Concept/reference review commands record trusted local human decisions; never invoke them merely because implementation or tests were authorized. Show the actual image/evidence and exact binding first. Missing, rejected, stale, unsupported or unresolved references remain blocked, even if a caller supplied old foundation approval rows. Schema 1/2 remains backward compatible for historical foundation operations; Phase 2 and future Blender executors require schema 3 intake verification.

Phase 4 calibration/Preview approvals need their own exact evidence binding and actual human decision. Do not invoke them because implementation was requested. Production FFmpeg inspection rejects fixture-scoped calibration. Preview approval never grants render budget or starts final rendering; Phase 3 actual acceptance and real Preview acceptance remain waiting.

Phase 6–8 implementation does not waive deferred Phase 3–5 actual acceptance. Local generic_prepared is not full MVP certification. Actual Adobe activation/preparation requires rechecking official sources, explicit rights/AI classification and genuine media evidence. The user chose manual upload only. Do not configure SFTP/credentials, call a transport or automate browser uploading. Prepare local videos and copy-ready approved metadata without CSV and record outcomes only when the user reports them. Retired real send paths are blocked even with old authorizations; legacy receipt inspection/reconciliation stays local. Batch dispatch only invokes existing exact-job services; additional templates/providers remain disabled/unconfigured until their own evidence/scope exists.

The user also installed [28 auxiliary Blender Skills](../../../docs/blender-skills-integration.md) from EL4CTEO. The nine core responsibilities remain unchanged. Delegate technical proposals through blender-director; consult blender-core and suitable auxiliary references without adopting their headless/CLI fallback or automatic script-execution recipes. Their local integration boundaries and project guards take precedence. Installation is not Blender/MCP readiness or expanded production authorization.

The user also added [94 arjun988 auxiliary Skills](../../../docs/arjun988-blender-skills-integration.md), all named `arjun988-<upstream-name>`, for 131 project Skills including the core nine and prior 28 auxiliaries. The namespaced vendor director is advisory; the project entry point/coordinator stays unchanged. Consult the alias map and shared references without expanding scope, bypassing guards or executing vendor instructions automatically. MCP-only and Manual Upload remain mandatory.
