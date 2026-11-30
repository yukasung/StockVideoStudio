# StockVideoStudio

Local foundation and production specification. Phase 0 prepared 2026-11-28; accepted interview update 2026-11-29 (Asia/Bangkok).

StockVideoStudio will turn short natural-language requests into original, reviewed stock animation projects using Codex Skills, deterministic Python automation, Blender Eevee, FFmpeg/FFprobe, and SQLite. All working production assets stay inside one portable workspace. There is no web application in the initial MVP.

**Status:** the full production pipeline is not yet verified. A standalone portable environment setup helper is implemented and tested on macOS and Windows; Linux awaits verification. Phase 1.2 workspace/file-protection services are implemented and tested with the current cross-platform fixture suite; Phase 1.3 configuration/catalog/Keyword review services are implemented; Phase 1.4 pure project hierarchy/impact contracts are implemented; Phase 1.5 SQLite/artifact/manifest repository is implemented; Phase 1.6 stage gates and recoverable job services are implemented; Phase 1.7 foundation CLI and project entry Skill are implemented; Phase 1.8 local backup/restore and Git audit are implemented. Phase 2 Concept/Reference intake is implemented with user-selected capability-only acceptance; actual production Reference remains waiting. Phase 3 Template/Scene services and tests are implemented; actual acceptance is blocked by missing Blender, actual confirmed Reference and Tunnel source assets. Actual Phase 3 Blender work is postponed by the user. Phase 4 Preview package/metrics/human-review services are implemented with fixtures; actual Preview acceptance remains pending. Phase 5 render/resume, delivery profiles and reviewed HD conversion are implemented with synthetic tests; actual native/HD acceptance remains pending. Phase 6 metadata/local preparation, Phase 7 batch/expansion/recovery services and Phase 8 manual Adobe Stock local preparation are implemented with fixtures; actual MVP and additional template acceptance remain pending; the user uploads/submits manually without CSV. No packages, skills, templates, images, videos, runtime databases, or production projects were created in Phase 0.

Current Blender integration decision: **use MCP for Blender communication**. Read-only MCP inspection is accepted on this host; typed mutation acceptance remains pending, and existing direct CLI adapters do not establish MCP readiness. See [MCP boundary](docs/blender-mcp.md). Actual Blender work remains gated; Manual Upload is unchanged.

The project also includes [28 auxiliary Blender Skills](docs/blender-skills-integration.md) from EL4CTEO alongside its nine core Skills (37 after that installation). The user also added [94 arjun988 Skills](docs/arjun988-blender-skills-integration.md) under `arjun988-` aliases: **131 project Skills total**. Both auxiliary sets retain the MCP-only/approval/file-protection/Manual Upload boundaries and do not enable production by themselves.

ย้ายเครื่อง/เริ่มแชตใหม่: อ่าน [โน้ตส่งต่องานและรายการงานค้าง](docs/handoff-new-machine.md) ก่อน setup หรือเริ่ม Blender/MCP บนเครื่องใหม่

Latest planned operator workflow: [Template-based batch construction and continuous rendering](docs/batch-template-production.md). Build from selected images in passes, review stills before animation, approve the render subset, derive HD only from validated 4K video, and review metadata one animation at a time. The persistent unattended runner and MCP integration remain unimplemented/unaccepted; this is not production readiness.

Blender MCP research: [conditional server recommendation and adapter/test plan](docs/blender-mcp-evaluation.md). No deployment or actual connection has been accepted.

MCP steps 1–4: [contracts, read-only SDK capture and typed guarded Scene/still integration](docs/blender-mcp-contracts.md) are implemented. MCP for Blender 2.4.0/addon protocol 17 and the application-level status/Scene handshake are accepted on this Windows host. [Project-local typed bridge runtime](docs/blender-bridge-runtime.md) source and offline tests now exist, but the extension is not installed/configured/started and the current server's broad execute-code tool is deliberately not used. `mcp-scene-readiness` therefore remains blocked and `production_ready=false`. No live mutation, final render or unattended execution is enabled.

Skills are organized by [routing priorities](docs/skill-routing.md), with [all 131 assignments](docs/skill-routing.json). Nine core owners remain; one primary technical reference is selected per concern, with secondary/style/reserve references loaded only as relevant.

Older Blender work: [planned legacy intake and Category review](docs/legacy-blender-intake.md) supports awaiting-category records before project allocation, immutable source preservation and human-confirmed classification. No actual importer or legacy file inspection is implemented by this plan.

Already rendered videos: [planned existing-video intake](docs/existing-render-intake.md) validates existing files without rerendering, derives HD from accepted 4K, and reviews Category/Title/Keywords per animation. Original media is preserved; Manual Upload uses copy-ready metadata without CSV.

Planned orientation support: [16:9 and 9:16 in one project](docs/dual-aspect-presentations.md), with separate landscape-4K and portrait-FHD Blender files, independent cameras/Previews/approvals, landscape HD from landscape 4K, and direct portrait 1080×1920 rendering. Current production guards remain 16:9-only until implementation/acceptance; no portrait capability is enabled by this documentation.

## Read the specification

| Document | Purpose |
| --- | --- |
| [arjun988 Blender Skills](docs/arjun988-blender-skills-integration.md) | 94 namespaced references, shared documents, license and provenance |
| [Auxiliary Blender Skills](docs/blender-skills-integration.md) | Pinned vendor package, local boundaries, license and installation integrity |
| [Blender MCP decision](docs/blender-mcp.md) | Required transport, preserved guards and pending adapter/connection acceptance |
| [Phase 6–8 readiness](docs/phase-6-8-readiness.md) | System completion, tests and outstanding actual-production gates |
| [Phase 6 metadata](docs/phase-6-metadata-preparation.md) | Exact English metadata review and generic/Adobe local preparation |
| [Phase 7 batches](docs/phase-7-batches-expansion.md) | Bounded requests, one-job scheduling and per-template acceptance |
| [Phase 8 Adobe uploads](docs/phase-8-adobe-upload.md) | Local video/CSV packages and human-reported Portal outcomes |
| [Phase 5 delivery](docs/phase-5-render-delivery.md) | Sample budgets, verified frame recovery, native encoding and reviewed HD conversion |
| [Phase 5 readiness](docs/phase-5-readiness.md) | System tests and pending actual-output acceptance |
| [Phase 4 Preview / review](docs/phase-4-previews.md) | Versioned calibration, full-decode packages and hash-bound human review |
| [Phase 4 readiness](docs/phase-4-readiness.md) | System/fixture evidence while actual Blender work is postponed |
| [Phase 3 Template / Scene](docs/phase-3-templates-scenes.md) | Guarded source/master bundles, consolidated plans and bounded scene assembly |
| [Phase 3 readiness](docs/phase-3-readiness.md) | Executed protocol tests, missing prerequisites and actual-render acceptance still blocked |
| [Phase 2 Concept / Reference](docs/phase-2-concepts-references.md) | Versioned concepts, prompt handoff, PNG import and exact human reference review |
| [Phase 2 acceptance](docs/phase-2-acceptance.md) | Capability-only tests and actual-reference waiting boundary |
| [Phase 1 acceptance](docs/phase-1-acceptance.md) | Executed foundation checks, recovery evidence and portability limits |
| [Phase 1.8 backup / restore](docs/phase-1-8-backup.md) | Consistent local snapshots, isolated recovery and Git exclusions |
| [Interview decisions](docs/interview-decisions.md) | Complete accepted interview summary and deferred choices |
| [Phase 1.7 CLI / Skill](docs/phase-1-7-cli.md) | Guarded foundation operator commands and project entry Skill |
| [Phase 1.6 workflow](docs/phase-1-6-workflow.md) | Scoped decisions, pipeline gates, migration and recoverable single-worker claims |
| [Phase 1.5 persistence](docs/phase-1-5-repository.md) | SQLite snapshots, immutable artifacts, recovery and manifest projections |
| [Phase 1.4 models](docs/phase-1-4-projects.md) | Immutable project hierarchy, native output limits and scoped impact rules |
| [Phase 1.3 catalogs](docs/phase-1-3-catalogs.md) | Configuration, independent catalogs and immutable source/draft/approved keyword packs |
| [Phase 1.2 workspace](docs/phase-1-2-workspace.md) | Workspace service, immutable writes, managed summaries and test evidence |
| [Portable setup](docs/setup.md) | Shared offline environment checker/setup for Windows, macOS and Linux; macOS verified so far |
| [PC setup](docs/setup-pc.md) | Windows handoff, Python pin, local environment and separate asset backup |
| [Phase 1.1 environment](docs/phase-1-1-environment.md) | Observed Mac capabilities, selected Python and proposed Blender |
| [Phase 1 steps](docs/phase-1.md) | Ordered 1.1–1.8 foundation backlog and acceptance gates |
| [Metadata and Master Keywords](docs/metadata.md) | Authoring, approval, provenance and Adobe ordering contract |
| [AGENTS.md](AGENTS.md) | Instructions and file-protection boundaries for future work |
| [Mission](docs/mission.md) | Outcomes, boundaries, environment inspection, and reuse findings |
| [Requirements](docs/requirements.md) | Requirement IDs and acceptance traceability |
| [Architecture](docs/architecture.md) | Module boundaries, skill contracts, providers, and workspace layout |
| [Technology stack](docs/tech-stack.md) | Dependency policy, portability, compatibility, and sources |
| [Workflow](docs/workflow.md) | Production stages, approvals, retries, and submission boundaries |
| [Data model](docs/data-model.md) | SQLite entities, artifact manifests, and recovery semantics |
| [Implementation plan](docs/plan.md) | Independently testable phases and exit gates |
| [Validation](docs/validation.md) | Reference, loop, visual, output, and metadata checks |
| [Roadmap](docs/roadmap.md) | Release gates, Git, backups, migration, and decisions |

## Proposed architecture and workspace

A local modular monolith exposes one Python CLI/service layer. The `stock-video-studio` skill interprets requests and routes specialist work. Skills propose creative decisions; Python validates inputs, protects files, executes tools, and records jobs. SQLite holds production state and history. JSON holds configuration, catalogs, and project manifests. Markdown holds human-readable concepts, analysis, and metadata.

```text
StockVideoStudio/
  .agents/skills/       Nine project skills, added in approved implementation phases
  docs/                Specifications and decisions
  config/              Portable defaults and machine-local overrides
  catalog/             Categories, animation types, and keyword libraries
  templates/blender/   Immutable, versioned master templates
  styles/              Versioned visual styles and compatibility rules
  assets/              Reusable, licensed assets and deferred source intake
  prompts/             Versioned reusable prompt recipes
  projects/            <YYYYMM>/<project-id>-<project-name>/
  src/                 Python package and Blender execution scripts
  platforms/           Policy profiles and platform-specific submission records
  scripts/             Thin operator and maintenance commands
  tests/               Behavioral, integration, and acceptance checks
  runtime/             SQLite, jobs, logs, intake, scratch, and backup staging
```

The initial 11 planning documents have been expanded with the accepted interview contracts. The tree above is a design, not empty-directory scaffolding. Month/project directories are created on demand. Functional project subfolders hold references, plans, copied dependencies, revisions, previews, validation, approvals, cache and metadata. HD/4K share exports/ without resolution subdirectories.

## First MVP

One Cybersecurity Tunnel Loop: original concept, verified standalone reference, immutable template copy, Eevee scene, previews, loop validation, consolidated-plan, preview and sample-render budget approvals, 4K render, Full HD downscale, English metadata, history, and approved generic metadata/local preparation. Object Reveal and a newly constructed procedural scene additionally reach reviewed Preview after Phase 1. Platform-specific readiness waits for target selection. Proposed creative/technical defaults are 10 seconds, 30 fps, 3840×2160 and 1920×1080, silent SDR; these require confirmation before production and are not claims of platform compliance.

The MVP prepares a package for human upload and submission. Later controlled uploads require explicit destination/file authorization. **Automatic submission is prohibited in every phase.**

## Findings and next decision

The current workspace is `/Users/chainarongjaykeaw/Projects/StockVideoStudio`; `D:\Projects\StockVideoStudio` is a portability target from the brief, not an accessible source directory. The workspace was empty at initial inspection; Git main was subsequently initialized and pushed with commit b594e73. Python 3.9.6 and Git 2.54.0 were observed; Blender, FFmpeg, FFprobe, and Git LFS were absent from PATH. No reusable production assets were found in the bounded inspection. See [mission](docs/mission.md) for limits.

Phase 1 foundation implementation is complete for current-host review. Phase 2 capability-only implementation is authorized and documented; Phase 3 implementation has now been requested; actual-reference production and actual Tunnel render acceptance remain blocked by missing prerequisites. This does not approve package installation, paid generation, migration, upload, or production rendering. Decisions and risks are listed in [roadmap](docs/roadmap.md).

Tunnel source inspection is now part of Phase 3 readiness and remains waiting for supplied files. The user has an existing .blend but has not supplied its path/dependencies. It is not a prerequisite for Phase 1. Template/new-scene routes, copied versioned libraries, scoped revisions and Category/Motion Master Keywords are detailed in the linked interview documents.

## Foundation operator commands

Use existing Python 3.12.15 (no dependency installation required):

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/studio.py doctor
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/studio.py status
```

The project [stock-video-studio Skill](.agents/skills/stock-video-studio/SKILL.md) routes foundation and Concept/Reference intake operations. See the Phase 2 contract for explicit schema-3 migration; no DB is initialized automatically. Guarded scene assembly is implemented but actual Blender execution remains unverified here. Preview package validation/review is implemented; actual Blender Preview generation remains a handoff while Phase 3 is postponed. Guarded Phase 5 render/recovery and HD conversion services are implemented; actual native/HD acceptance remains pending. The user uploads manually; local Adobe video/CSV packages and human-reported outcome records are implemented. SFTP/programmatic upload is retired. No automated submission executor exists. See the CLI contract above before running mutating init/migrate commands.
