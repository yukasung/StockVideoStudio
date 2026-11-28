# StockVideoStudio

Phase 0 — planning and specification. Prepared 2026-11-28 (Asia/Bangkok).

StockVideoStudio will turn short natural-language requests into original, reviewed stock animation projects using Codex Skills, deterministic Python automation, Blender Eevee, FFmpeg/FFprobe, and SQLite. All working production assets stay inside one portable workspace. There is no web application in the initial MVP.

**Status:** specification only; nothing is implemented or production-ready. Phase 1 requires user approval. No packages, skills, templates, images, videos, runtime databases, or production projects were created in Phase 0.

## Read the specification

| Document | Purpose |
| --- | --- |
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
  assets/              Reusable, licensed assets
  prompts/             Versioned reusable prompt recipes
  projects/            <category>/<YYYYMM>/<project-id>-<project-name>/
  src/                 Python package and Blender execution scripts
  platforms/           Policy profiles and platform-specific submission records
  scripts/             Thin operator and maintenance commands
  tests/               Behavioral, integration, and acceptance checks
  runtime/             SQLite, jobs, logs, intake, frame caches, and backup staging
```

Only this README, AGENTS.md, and the nine requested files in `docs/` exist after Phase 0. The tree above is a design, not an instruction to create empty directories. Category/month directories are created on demand. HD and 4K files share one project directory, with no resolution subdirectories.

## First MVP

One Cybersecurity Tunnel Loop: original concept, verified standalone reference, immutable template copy, Eevee scene, previews, loop validation, explicit preview approval, 4K render, Full HD downscale, English metadata, history, and a local submission-ready record. Proposed creative/technical defaults are 10 seconds, 30 fps, 3840×2160 and 1920×1080, silent SDR; these require confirmation before production and are not claims of platform compliance.

The MVP prepares a package for human upload and submission. Later controlled uploads require explicit destination/file authorization. **Automatic submission is prohibited in every phase.**

## Findings and next decision

The current workspace is `/Users/chainarongjaykeaw/Projects/StockVideoStudio`; `D:\Projects\StockVideoStudio` is a portability target from the brief, not an accessible source directory. The workspace was empty. Python 3.9.6 and Git 2.54.0 were observed; Blender, FFmpeg, FFprobe, and Git LFS were absent from PATH. No reusable production assets were found in the bounded inspection. See [mission](docs/mission.md) for limits.

Approve Phase 1 to implement the local foundation, configuration, manifest/state contracts, and protection checks. This does not approve package installation, paid generation, migration, upload, or production rendering. Decisions and risks are listed in [roadmap](docs/roadmap.md).
