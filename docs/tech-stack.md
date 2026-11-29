# Technology stack and compatibility

Status: proposed; no dependencies installed. Environment findings are in [mission](mission.md).

## Selected stack

| Technology | Role | Proposed decision |
| --- | --- | --- |
| Codex and project Skills | Natural-language direction, concepts, review, metadata | Nine skills routed through stock-video-studio; persistent state outside chat |
| Host Python | Deterministic CLI, filesystem guards, process control, SQLite | User selected existing CPython 3.12.15 arm64 on 2026-11-29; no upgrade/install authorized |
| Blender through MCP | Eevee scene inspection/building/rendering via a guarded adapter | User-selected transport; server/add-on selection, adapter migration and real compatibility evidence pending. No direct CLI fallback; see [MCP contract](blender-mcp.md) |
| FFmpeg | Preview/final encoding and HD conversion | Pin tested binary/build and required encoders; inspect capabilities rather than assuming codecs exist |
| FFprobe | Machine-readable output properties | Parse JSON; verify stream, frame count/timing, dimensions, color tags, and audio presence |
| SQLite | State, jobs, approvals, history, submission records | Python standard-library sqlite3; one local writer/worker; foreign keys, transactions, busy timeout, explicit migrations |
| JSON | Config, catalogs, manifests, tool results | Versioned schemas with deterministic validation; choose standard-library validation initially or authorize a schema dependency |
| Markdown | Human-readable concepts, reference analysis, metadata, documentation | Structured required fields plus artifact/hash evidence |
| Git / selective Git LFS | Source and selected reusable binary versioning | LFS only for explicitly selected masters/reusable assets |

Do not add a web framework, database server, message broker, Vercel/eve runtime, or external agent SDK for the MVP. Standard-library `argparse`, `pathlib`, `subprocess`, `json`, `hashlib`, `uuid`, `logging`, `sqlite3`, and `unittest` cover the initial foundation. Future perceptual image metrics may need an approved image library; defer that dependency until Phase 4 defines the measurement. Avoid introducing a dependency merely for scaffolding.

## Local configuration and portability

Portable configuration stores forward-slash workspace-relative artifact paths. Machine-local ignored overrides contain executable paths and optional service endpoints. Credential values come from local secret configuration or environment, referenced by variable/key name only. Configuration precedence: portable defaults → workspace settings → ignored machine-local settings → explicit validated command options; record resolved non-secret settings on each job. Do not read/dump all environment variables.

Root discovery uses an explicit workspace argument or validated project marker, not an assumed working directory. Canonicalize and check containment before reads/writes; check target parents and symlinks/junctions. External source imports are read-only and explicitly scoped. Reject Windows reserved names, unsafe Unicode/path characters, absolute artifact paths, `..`, and case-insensitive collisions; keep slugs short for Windows path compatibility. Reopen Blender dependencies with relative paths or pack licensed assets; verify no missing external libraries after relocation.

Invoke subprocesses with argument arrays and `shell=False`. Use process cancellation, timeouts where appropriate, distinct per-attempt logs, explicit exit-code checking, and post-run artifact validation. Disable untrusted embedded Blender scripts; only invoke reviewed workspace scripts explicitly. Never include secret values in process arguments or logged command lines. Blender CLI argument ordering is meaningful; scene load, settings/scripts, and render action order must be verified against the selected build. [Blender command-line rendering](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html).

## Proposed MVP media profile

Candidate internal profile: 3840×2160, exact 30/1 fps, 300 unique frames over 10 seconds, progressive, square pixels, silent SDR; Full HD derivative at 1920×1080 with the same timing. Render recoverable lossless frames, then encode H.264 MP4 with `yuv420p` as an evaluation candidate. This is an internal baseline, not a universal stock delivery standard. Final container, codec, bitrate/quality and color pipeline must be selected against the chosen platform and tested before production. A platform may require a different output profile.

Pin Blender view transform/look and exposure; define conversion from rendered frames to delivery color space and explicit range/transfer/primaries tags. Validate actual pixel appearance and tagging together. Do not assume a color tag transforms pixels. Avoid audio by default. Do not use upscaling to advertise native 4K. Preview encoding is separate from final delivery encoding.

FFmpeg supports frame-sequence input and encoding; wrappers must use an explicit input framerate and refuse existing output paths. [FFmpeg documentation](https://ffmpeg.org/ffmpeg.html). FFprobe supplies machine-readable stream/container properties; probing alone does not establish complete decodability or visual quality. [FFprobe documentation](https://ffmpeg.org/ffprobe.html).

## Capability gate

Before first production, `doctor` must inspect: selected tool paths/versions; required Blender engine; GPU/headless render feasibility; host versus bundled Python; FFmpeg encoders/pixel formats; disk capacity; write access; SQLite version and backup capability; reference-provider availability/containment; and platform profile freshness. Missing capabilities produce a plan and blocked stage, never an automatic install.

Record a compatibility matrix per tested OS/toolchain/template. Phase 1 can run unit tests without Blender; Phase 3 requires a real Blender smoke scene. Claim only the combinations actually tested. Bare python3 resolves to 3.9.6; the user selected existing uv-managed 3.12.15 explicitly. Use the selected executable for future work. See [Phase 1.1 inventory](phase-1-1-environment.md) for evidence and the proposed Blender 5.2.4 LTS Apple Silicon candidate.

## Policy sources and update policy

Technical behavior must be checked against the selected installed versions; “latest” documentation may describe a different release. Recheck marketplace sources at profile activation and each submission preparation, recording checked date, URL, profile version, and interpretation. If automated access fails, operator review is required. Keyword limits, duration/codec rules, release requirements, and AI disclosure rules are data in platform profiles, not hardcoded universal constants.

Examples checked on 2026-11-28: Adobe's FAQ permits qualifying generative AI videos subject to its requirements and labeling. [Adobe Stock generative AI FAQ](https://helpx.adobe.com/stock/contributor/submit-your-content/submit-generative-ai-content/adobe-stock-generative-ai-faq.html). Shutterstock's contributor policy rejects AI-generated content. [Shutterstock AI content policy](https://submit.shutterstock.com/help/en/articles/10594622-content-policy-updates-ai-generated-content).

These examples do not determine how an independently modeled Blender animation inspired by an AI reference must be classified. Record the actual AI use and have the operator resolve the chosen platform's interpretation. Until resolved, eligibility/disclosure is `review_required`; do not infer permission from another platform.

Use consistent SQLite snapshots rather than copying a live main database file alone. The online backup mechanism is appropriate for snapshot creation. [SQLite backup documentation](https://sqlite.org/backup.html). The backup/restore procedure is specified in roadmap.md.

## Interview compatibility boundary

Eevee is the first production engine; record engine-specific template/material/style compatibility so Cycles can be added later. Initial clips include loop and start–end, one shot, 16:9, no simulation bake. Target platform remains undecided; Adobe top-10 ordering is a known profile rule in [metadata](metadata.md), not a selected destination. No new library/runtime dependency is implied by the interview. Actual Tunnel .blend/texture inspection is deferred until before Phase 3.


Current Blender transport requirement: MCP only through existing service guards. Direct Blender CLI/process details above describe the previous implementation. No MCP tools are exposed in this session; no server/add-on or adapter is configured/verified. Do not execute the previous Blender routes as a fallback. Existing subprocess use for non-Blender tools is unaffected. See [decision](blender-mcp.md).
