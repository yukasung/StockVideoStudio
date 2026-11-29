# Phase 1.1 — environment inventory and proposed baseline

Inspected 2026-11-29, Asia/Bangkok. Scope: read-only environment inspection plus this report. No packages/interpreters installed, virtual environment created, application code written, Blender files inspected, rendering performed, or Phase 1.2 started. The user subsequently selected existing Python 3.12.15 as the starting interpreter. Blender remains a proposal; installation and Phase 1.2 are not authorized.

## Observed environment

| Item | Observation |
| --- | --- |
| Workspace | /Users/chainarongjaykeaw/Projects/StockVideoStudio; writable; local macOS checkout |
| Git | 2.54.0 (Apple Git-157); main; HEAD 418bafeea83281a8e96e3529a35bfec5fb5d5c6f; clean before this report |
| Origin | https://github.com/yukasung/StockVideoStudio.git; no remote mutation performed |
| OS / hardware | macOS 27.2.1 build 26B131; arm64; Apple M1, 8-core GPU, Metal 4 reported |
| Memory | 8 GiB unified memory; actual scene capacity not benchmarked |
| Disk | APFS data volume reports 23 GiB available; snapshot only, not a render budget |
| Default Python | /usr/bin/python3 resolves to Command Line Tools Python 3.9.6 |
| Additional Python | uv-managed CPython 3.12.15 at ~/.local/share/uv/python/cpython-3.12.15-macos-aarch64-none/bin/python3.12; invoked directly for version/module inspection |
| uv | 0.13.5, already installed via Homebrew |
| Homebrew | 7.0.14, already installed; no update/install performed |
| SQLite | Default Python reports SQLite 3.54.0 and backup API present; actual implementation interpreter must be checked separately at setup |
| Missing from PATH | Blender, FFmpeg, FFprobe and git-lfs |
| Blender app | No Blender match in /Applications in bounded inspection; other installation locations not exhaustively searched |

uv python list was run with --only-installed --offline; no interpreter download requested. No credentials or full environment dump were collected. Read-only checks do not establish runtime/render compatibility. Windows is a portability target, not tested support.

## Accepted interpreter decision

On 2026-11-29 the user selected the existing uv-managed **CPython 3.12.15 arm64** for the initial foundation. This supersedes the earlier 3.14.10 recommendation; no Python installation/upgrade is required for this choice. It does not claim 3.12.15 is the newest patch. The selected binary was inspected directly: SQLite 3.53.1, OpenSSL 3.5.9; venv, unittest, argparse, tomllib and sqlite3 are present.

Use its explicit executable path when future development is authorized, because bare python3 still resolves to Apple's Command Line Tools 3.9.6. Do not replace the system interpreter or change global PATH. A project-local .venv remains a later setup proposal; no environment or pin file has been created. Ordinary operations must not trigger implicit uv downloads or dependency synchronization.

Host automation Python is independent of Blender's bundled Python: Blender scripts will run via Blender CLI, not by importing bpy into the host interpreter. Version/compatibility tests remain necessary before production. See [uv Python management](https://docs.astral.sh/uv/concepts/python-versions/).

## Blender proposal for this machine

Recommend **Blender 5.2.4 LTS, macOS Apple Silicon (arm64)** as the first candidate to install and validate when authorized. The official release search result lists 5.2.4 on 2026-11-10 and the developer release schedule lists 5.2 LTS support through July 2028. A maintained LTS is appropriate for a new pinned automation/template workflow. This is a hardware-based candidate, not certification that the uninspected Tunnel source/add-ons will work unchanged.

The observed Apple M1/arm64 hardware and macOS 27.2.1 meet the published Apple Silicon/macOS baseline. Official requirements list 8 GB RAM minimum and 32 GB recommended: this machine is at the memory minimum, with CPU/GPU sharing 8 GiB. Do not interpret that as 8 GiB dedicated VRAM. No real launch, Eevee render, performance test or compatibility test has been performed.

**Alternative: Blender 4.5.17 LTS, Apple Silicon**, listed as updated 2026-11-24, if later source/add-on inspection establishes that the Tunnel requires the 4.5 line. Do not assume 4.5 is faster or more memory-efficient merely because it is older. Do not choose a Beta/daily build for the initial production baseline. Recheck exact available patches before a future installation.

Proposed initial operation: Eevee, one worker, small no-simulation scenes; 720p/1080p sample previews first, measure peak memory and frame/storage cost, then approve full 4K work. With only about 23 GiB free at inspection, final image sequences/cache need a measured capacity budget. No existing files are removed or relocated to make space.

Once installation is authorized, validate app launch/version, background CLI execution, a small Eevee scene and a representative frame before claiming readiness. Source .blend inspection remains deferred until before Phase 3, using an authorized copy and no automatic embedded-script execution. If source compatibility fails, report it before changing source/template or switching engine/version.

Sources checked 2026-11-29:

- [Official requirements](https://www.blender.org/download/requirements/): Apple Silicon support and memory requirements.
- [Blender 5.2 release](https://www.blender.org/releases/5-2/): 5.2.4 release entry.
- [Developer release schedule](https://projects.blender.org/blender/blender-developer-docs/src/branch/main/docs/release_notes/index.md): LTS support timeline.
- [Blender 4.5 release](https://www.blender.org/releases/4-5/): alternative 4.5.17 entry.

Evidence limit: direct opens of several blender.org pages returned 403; official-domain indexed excerpts supplied the release/requirements facts. Requirement and developer compatibility excerpts differ on the historical minimum macOS cutoff, so no exact older-OS cutoff is relied upon here; the observed macOS is above both. No installer was downloaded or checked.

## Tools and dependencies by stage

| Stage | Required / proposed | Decision |
| --- | --- | --- |
| Phase 1 | Python, existing Git, sqlite3, argparse, pathlib, json, hashlib, uuid, logging, subprocess, unittest, venv | Standard library first; zero third-party runtime packages proposed |
| Setup helper | Existing uv | Reuse after setup approval; no need to install another manager |
| Phase 1 config validation | Explicit validators for supported contracts | Do not claim full JSON Schema support without implementing/choosing an appropriate validator; revisit dependency if needed |
| Packaging | src/stock_video_studio package; pyproject.toml later | Keep CLI thin over guarded services; choose build backend only when installation/package build is actually required |
| Tests | unittest and small workspace-contained fixtures | No pytest, Ruff or pre-commit installation required for foundation; optional later decision |
| Before Phase 3 | Blender build with Eevee | Propose 5.2.4 LTS Apple Silicon; confirm on actual source before production. 4.5.17 is a compatibility alternative. No install authorized |
| Preview/final production | FFmpeg and FFprobe with tested encoders | Select/pin before media tests; no current need to install |
| Reusable binary tracking | Git LFS | Defer until explicit LFS strategy and storage budget approval |
| Later | Image generation APIs, image measurement packages, Cycles/simulation tools | Add only for concrete approved features; not Phase 1 dependencies |

No web server, Docker service, external database or agent framework is required for Phase 1. SQLite is bundled with the selected Python; no separate database server installation is needed. Confirm interpreter sqlite3/backup capability and TLS after any future setup.

## Contract map and limits

- [Architecture](architecture.md): one workspace; projects by month/ID; functional folders; template and new-scene routes; immutable copies of versioned components.
- [Data model](data-model.md): SQLite state/selection authority, immutable artifact payloads, scoped revisions/shots/presentations/outputs, hashes and recovery.
- [Workflow](workflow.md): reference/consolidated-plan/script/preview/budget/metadata gates and bounded resume; no automatic submission.
- [Metadata](metadata.md): preserve user sources, reviewed versioned keyword packs, Category/Motion composition, exact approved English order; generic vs platform readiness.
- [Phase 1](phase-1.md): 1.2–1.8 remain unstarted. Implement only foundation capabilities when authorized; real Blender/media tests occur later.

MVP remains one Eevee Tunnel Loop through generic preparation plus Object Reveal/new procedural Preview probes after Phase 1. Initial one-shot 16:9/no bake; multi-aspect, multi-shot, Cycles and simulation are deferred. Existing Tunnel source inspection is deferred until before Phase 3 and does not block Phase 1.

8 GiB RAM and 23 GiB available disk are observed limits, not proof that a 4K scene will fit. Use one worker as planned and benchmark scene/sample renders before choosing full-render budgets; no media benchmark or cleanup performed here.

## Exit and next decision

Environment review and Blender proposal are complete. Python 3.12.15 is accepted for the starting baseline. Standard-library foundation, unittest and existing uv remain the proposal; Blender 5.2.4 LTS Apple Silicon is recommended subject to later installation/scene validation. Installation, virtual environment setup, Phase 1.2, Blender file inspection and commit/push have not been authorized or performed. Stop here for the user's next scope instruction.
