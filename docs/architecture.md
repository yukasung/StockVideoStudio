# Architecture

Status: modular monolith design. Foundation modules, CLI, entry Skill and backup/Git policy are implemented through Phase 1.8, with Phase 2 intake, Phase 3 Template/Scene services and Phase 4 Preview package/review services added; production components below remain planned. See [acceptance](phase-1-acceptance.md).

## Execution model

```mermaid
flowchart TD
  U[Operator request / approval] --> S[stock-video-studio skill]
  S --> K[Specialist skills: creative proposals and review]
  K --> S
  S --> C[Python CLI and service layer]
  C --> D[(SQLite state and queue)]
  C --> W[Workspace manifests and immutable artifacts]
  C --> I[Reference provider adapters]
  C --> A[Planned guarded Blender MCP adapter]
  A --> B[Selected MCP integration and Blender session]
  C --> F[FFmpeg / FFprobe]
  C --> P[Local platform package]
  P --> H[Human upload and submission in MVP]
```

One local process claims a job, calls deterministic services, and dispatches creative tasks to the current Codex session. Skills are instruction packages, not background daemons or independently deployed agents. Long-lived state belongs to SQLite/artifacts rather than chat memory. The Python worker pauses when a creative response, reference, or approval is unavailable. No cloud queue, broker, agent SDK, web server, or network database is required.

## Proposed Python boundaries

All modules will live within `src/stock_video_studio/`; use functions/classes inside these modules before adding packages without need.

| Module | Owns | Must not own |
| --- | --- | --- |
| cli / application | Validated commands, orchestration, stage prerequisites, state transitions | Creative provider-specific implementation |
| workspace / config | Root resolution, containment, unique allocation, validated config/catalog loading | Asset deletion or silent fallbacks |
| projects / repository | Manifests, artifacts, SQLite transactions, events, approvals, history queries | Rendering decisions |
| intake / reference_image | Concept reservations/similarity, recipe handoff, bounded PNG decode, provenance and human reference review | Provider network calls, automatic approval or rendering unverified references |
| templates / blender | Template compatibility, immutable copy, scene parameters; future Blender execution through the guarded MCP adapter | Modifying a master or accepting embedded scripts blindly |
| validation | Deterministic measurements and structured human judgments | Approving its own subjective failures |
| media | Encoding, probing, full decode, HD conversion, filenames | Replacing source videos |
| metadata / platforms | Render-grounded metadata, profile validation, local records; later upload adapter | Automatic submission |
| backup / git_policy | Coherent local snapshots, isolated recovery, index/exclusion inspection | Offsite transfer, deletion, auto-resume, staging or Git LFS configuration |
| jobs | Claims, retries, cancellation, reconciliation, resume | Separate implementation of stage rules |

`src/.../blender_scripts/` contains scripts executed using Blender's bundled Python. The host Python process does not import `bpy`. `scripts/` is limited to thin operator/maintenance wrappers; reusable logic stays in the package. CLI commands proposed for implementation include `doctor`, `plan`, `reference import`, `preview`, `approve`, `render`, `resume`, `convert`, `metadata`, `prepare`, `history`, and later `batch`/`upload`. The foundation doctor/history routes are available; production commands remain planned. Each production command uses the same entry-point orchestration and service prerequisites.

## Skill contracts

Locations are `.agents/skills/<name>/SKILL.md`; the entry, director and reference-designer Skills are implemented, with blender-director added for Phase 3 and renderer/validator Skills added for Phase 4, converter added in Phase 5, and metadata/publisher added in Phase 6–8. Keep project-only behavior here; reuse installed capabilities instead of copying provider code. Skill routing does not bypass file guards, reference gates, or approval requirements.

| Skill | Trigger / responsibility | Inputs → outputs | Boundary |
| --- | --- | --- | --- |
| stock-video-studio | Primary entry for all production requests; interpret, route, coordinate, explain waits | Request + state → validated production intent and next stage | Python alone commits state and tool execution; no creative duplication |
| stock-video-director | Original concept, category, animation type, novelty rationale, batch diversity | Intent + catalog + history candidates → concept specification, seed, similarity decisions | No reference generation or scene execution |
| stock-video-reference-designer | Practical Eevee prompt, generation/import coordination, reference analysis/provenance | Concept + provider capability → prompt, standalone image candidate, analysis and verification evidence | Reuse imagegen if available; no automatic approval or Blender work |
| blender-director | Template selection, scene/animation plan, approved Blender parameters/scripts | Verified reference + approved route/components (compatible master when used) → scene proposal and preview request | Never edit masters or overwrite scenes; not quality approver |
| stock-video-validator | Interpret technical findings, inspect visual/temporal quality, report pass/fail/review | Reference/previews/finals + measurements → evidence-linked assessment | Python computes checks; operator supplies required approvals |
| stock-video-renderer | Render profile selection, render/resume requests, frame inventory interpretation | Approved scene + profile → render request and render report | No conversion, metadata, upload, or rule waiver |
| stock-video-converter | Select compatible downscale/encode parameters and review results | Validated 4K + profile → HD request and comparison assessment | Preserve source; no upscaling to claim native 4K |
| stock-video-metadata | English title, description, ranked relevant keywords, shared variant details | Actual final-video evidence + catalog + policy → metadata proposal | Cannot infer content solely from concept/reference or change platform limits |
| stock-video-publisher | Local submission preparation; later authorized upload assistance and status recording | Validated outputs + metadata + rights + profile → local readiness/record | No automatic submission; no implicit upload authorization |

Common handoff: `schema_version`, request/project ID, stage, input artifact hashes, proposed values, evidence pointers, warnings, and decision (`ready`, `needs_input`, `rejected`). Python validates the response; unstructured chat text is not executable state. Specialist instructions reference the shared service contracts instead of maintaining separate copies of invariants. Direct specialist invocation routes through stock-video-studio before any production mutation.

## Workspace design

| Root | Contents and lifecycle |
| --- | --- |
| .agents/skills/ | Nine specified skills, introduced when phase needs them |
| docs/ | These specifications and later accepted decision records |
| config/ | Portable defaults, schema/version references, ignored machine-local executable overrides |
| catalog/ | Categories, subcategories, animation types, ranked keyword libraries; JSON |
| templates/blender/ | `<type>/<version>/master.blend` plus manifest, hash, dependency inventory, compatibility record |
| assets/ | Reusable meshes/materials/textures/fonts with license and checksum inventory |
| styles/ | Versioned style definitions, examples, compatibility, dependencies and check profiles |
| prompts/ | Reusable concept/reference/metadata prompt recipes; per-project prompts live in project |
| projects/ | One directory per animation, including all deliverable resolutions |
| src/ | Monolith source and Blender scripts |
| platforms/ | Versioned policy profiles; ignored `<platform>/records/<project-id>/` readiness/upload/submission records |
| scripts/ | Operator wrappers and maintenance tools |
| tests/ | Focused behavioral/integration fixtures and acceptance cases |
| runtime/ | `studio.sqlite3`, job attempt logs, `intake/<request-id>/`, transient scratch, SQLite snapshots and backup staging |

Create only directories needed for an implemented feature or active job. `runtime/` is not disposable as a whole: it contains the authoritative database and history. Frame caches are reproducible but retained unless an operator explicitly authorizes cleanup.

## Project layout and composition

Accepted interview revision 2026-11-29; [decision record](interview-decisions.md) and [metadata contract](metadata.md) provide details. Create only used directories. Category/subcategory, visual style, technique and motion are separate IDs; content grouping never determines a file path. Collection and source-project IDs relate variants, each of which remains a separate animation/project.

```text
projects/<YYYYMM>/<project-id>-<name>/
  project.json
  concept.md
  references/                 # immutable selected/copied images, prompts, analysis
  plans/                      # versioned consolidated plans
  dependencies/               # exact copied master/assets, provenance manifest
  revisions/r001/             # scene.blend, settings and approved job scripts
  previews/                   # revision + shot + aspect in artifact names
  validation/                 # versioned results and evidence
  approvals/                  # immutable review records/projections
  cache/                      # frame attempts; future bake caches
  exports/                    # all HD/4K/aspect output files together
  metadata/drafts/            # versioned metadata proposals
  metadata/approved/          # immutable approved versions
  metadata.md                 # single managed current overview
```

The old flat project layout is superseded. Frame caches belong to the project; runtime holds queue/DB/logs/intake and transient scratch, not a second authoritative frame inventory. No resolution-specific export folders. Use stable UUIDs, fixed creation month in configured timezone, UTC events, and descriptive immutable internal filenames. Approved Titles determine new delivery-copy names under the [batch production contract](batch-template-production.md), preserving existing scene/render sources. Names contain revision/shot/aspect/resolution where needed; manifest references select current artifacts.

Hierarchy: project → reviewable revision → shot → presentation (aspect/camera) → output profile/resolution. Current production implementation targets one shot and 16:9. The accepted [dual-aspect plan](dual-aspect-presentations.md) extends the planned scope to 16:9/9:16 in one project, with separate cameras/reviews/lineage; portrait is not enabled yet. Multi-shot and 1:1 remain deferred. Loop and start–end clips have different check sets. Simulation is deferred; cache descriptors reserve bake input/toolchain keys and status, not fake successful bakes.

Support template-based and newly constructed scenes. The director proposes a route and the user approves it in the consolidated plan. Prefer existing components; new job-specific scripts require explanation and explicit confirmation before authoring, review and testing on a workspace-contained scene copy. A template route copies the master first; a new-scene route has no fabricated template ID. No automatic execution of embedded imported scripts.

Add `styles/` for immutable versioned style definitions: parameters/configuration, example references, component dependencies, engine/technique compatibility and validation rules. Reusable components live in assets with the same version/provenance/test discipline. Copy selected versions into project dependencies; library updates do not mutate projects. Promotion into libraries requires user approval and complete parameters, compatibility, provenance and tests. Proposed library updates create a new project revision only after project-specific approval.

Dependencies are scoped to shared animation/material/lighting inputs, shot inputs, aspect-specific cameras and delivery profiles. Maintain input hashes per scope: a camera-only revision does not invalidate other presentations merely because a monolithic .blend file changed. Retain explicit validated scope equivalence evidence; if independence cannot be established, conservatively invalidate affected renders rather than claim reuse. Shared animation changes invalidate all dependent presentations; metadata changes do not invalidate render frames.

Keep the nine core Skills. Add specialist Skills only for substantially different workflows (such as simulation/rigging) when implemented, never one Skill for every style. Stock-video-studio remains the production entry point.

## Reference-provider abstraction

Capabilities: `manual`, `interactive_chatgpt`, `api`, `comfyui`. Each declares supported sizes/formats, availability, cost/budget requirement, provenance fields, output transport, and workspace-containment capability. The generic contract is request → pending/completed/failed result, with request ID and artifact descriptors. Remote providers that support polling may add status lookup; manual/interactive completion is operator-delivered rather than a fictional API call.

1. Write one concept and reference prompt to `runtime/intake/<request-id>/` before allocating a production project.
2. Select an explicitly configured provider; do not silently fall back to a paid API.
3. For new concepts, import/copy one standalone candidate into a unique workspace path, validate decoding and provenance, and analyze practical Eevee implementation.
4. Operator confirms the reference. A variant may use an immutable copy of its source reference with an explicit change list and fresh confirmation; major composition changes require a new reference. Confirm the consolidated plan before scene construction, then allocate the project and copy selected dependencies.
5. When no valid selected or inherited reference exists, missing provider/image leaves `awaiting_reference`; uncertain rights or feasibility leaves `awaiting_reference_review`. No template copy or Blender scene construction proceeds.

Preserve original input bytes and hash. Normalize a non-PNG import to a new PNG without replacing the original; record transformation and both hashes. A corrupt or multi-panel/contact-sheet candidate is not verified. More than one candidate is allowed only as an explicit revision/variation request, with independent provenance and selection.

The built-in generation tool may first write outside this workspace. Under strict containment use manual import or a provider configured to write inside it. Enabling built-in staging/copy requires explicit approval of that limited external-staging exception; do not treat it as an external production workspace. Store the approved copy inside the workspace and never depend on an external generated path.

## Templates and extensibility

Catalog IDs: `tunnel-loop`, `wave-loop`, `particle-flow`, `floating-objects`, `radial-rotation`, `morphing`, `pattern-loop`, `smoke-and-energy`, `audio-waveform`, `transition-effects`. Only tunnel-loop is required in the first MVP. Audio waveform may use synthetic/cleared amplitude data; transitions may be intentionally non-looping and must never be mislabeled seamless. Smoke/energy simulations need bake and loop feasibility review before implementation.

Template manifest: stable ID, immutable semantic version, file SHA-256, supported Blender build/engine, exposed parameter schema, loop strategy, expected dependencies, author/license, resource budget, and validation evidence. Resolve exact versions, not “latest.” Hash before and after use. Produce new master versions only through a separate authorized authoring workflow; a production job never saves to a master. New categories and policy profiles are data additions; new animation techniques or providers add focused adapters behind existing contracts.

## Deferred Tunnel inspection

No Tunnel .blend/texture path has been supplied to this checkout. Phase 3 now authorizes the [read-only intake/inspection contract](phase-3-templates-scenes.md), but actual inspection remains blocked until files and Blender are available. Proposed intake is assets/intake/tunnel-source-001/, preserving source layout. Phase 1 defines the template manifest only. No master is currently certified ready; a new master from scratch is not the selected default.

## Implemented foundation operator surface

Phase 1.7 provides the [CLI and stock-video-studio Skill](phase-1-7-cli.md). The operator surface now includes foundation inspection/maintenance, Phase 1.8 backup, Phase 2 intake, Phase 3 scene assembly, Phase 4 Preview review and Phase 5 guarded delivery. Earlier design commands are available only where their concrete phase contracts document implementation. Phase 6–8 extend this with metadata, batch dispatch and disabled-by-default authorized Adobe uploads. Automated submission remains absent. All entry routes retain the shared service guards.

## Phase 3 concrete execution contracts

Template sources retain original relative names under assets/intake/<attempt>/source/. Approved immutable versions live under templates/blender/<id>/<version>/source/<entrypoint> with a manifest written last; ordinary production Workspace writes remain forbidden in that tree. Scene outputs/dependencies use unique revision staging and scenes/<attempt>/ bundles, preserving relative dependencies through copy/reopen. Phase 3 has no arbitrary script runner, Preview/video/final-render/upload executor or real compatibility evidence on this host. See its readiness report.

## Phase 4 implementation boundary

preview_metrics owns the versioned grid metric and frozen calibration profiles; preview_media owns existing-tool full decoding/timestamp evidence; previews owns package publication, human decisions and workflow integration. Actual Preview generation is a handoff, not a dummy executor. Phase 3 real Blender work is deferred; no actual Scene/reference/tool dependency is waived by fixture development. See [contracts](phase-4-previews.md).


## Phase 5 delivery services

`delivery.py` defines immutable SDR profiles and existing-tool adapters; `renders.py` coordinates sample/budget/render/recovery/conversion and human release using the existing Workflow/Repository/Workspace guards. No new queue or database schema. The converter project Skill is now available; metadata and publisher remain planned. Actual tooling/output acceptance remains pending. See [Phase 5 contracts](phase-5-render-delivery.md).


## Phase 6–8 implemented services

`metadata.py` owns grounded packages, exact English review, historical text rebind, approved reusable preferences, managed overview and local preparation. `batches.py` coordinates bounded intake/existing executor dispatch and per-type acceptance. `uploads.py` owns disabled account/request authorization, an existing-curl pinned SFTP adapter, immutable event receipts/uncertainty, local CSV mapping and human-observed status records. All nine core Skills exist. No new database schema, distributed worker, provider installation or submit executor is introduced. Actual production/template/live-account acceptance remains pending; see [readiness](phase-6-8-readiness.md).


Current upload policy (2026-11-29): the user uploads/submits manually in Adobe Contributor Portal. SFTP/programmatic transport and its account/authorization CLI routes are retired. Local metadata/video/CSV preparation and human-reported outcome records remain active; historical code/receipts are retained. See [manual upload contract](phase-8-adobe-upload.md).


## Required Blender MCP boundary

The user selected [MCP communication](blender-mcp.md) on 2026-11-29. It supersedes the direct Blender CLI transport proposal. Existing services still enforce filesystem/approval/state guards; specialists do not mutate Blender independently. MCP Steps 1–4 provide contracts/fake transport, read-only SDK capture, and an injected typed Scene/save/still backend plus still-before-motion review gate. MCP for Blender 2.4.0/protocol 17 passed read-only application inspection, but it lacks the typed bridge; no live mutation or render binding exists and execute-code is not a substitute. Missing accepted integration blocks operations without automatic CLI/UI fallback. Existing subprocess code/tests are retained as historical implementation, not active permission or MCP acceptance. FFmpeg/FFprobe and Manual Upload remain unchanged.

## Planned legacy intake boundary

[Legacy Blender intake](legacy-blender-intake.md) is a pre-project inventory/classification proposal path, separate from new Template construction. Python services will own selected-path inventory, immutable copy/hash evidence and decisions; specialist Skills only propose classifications from actual inspected evidence. All `.blend` loading/inspection/diagnostic rendering uses the accepted MCP boundary on copies with embedded autoexec disabled. A legacy scene may be its own project without an invented Template origin; reusable-master promotion is a separate proposal. Unknown categories stay in intake until confirmed, preserving existing Project validation. This is a design extension, not an implemented importer, automatic migration or change to Skill routing.

## Planned existing-render entry

[Existing-render intake](existing-render-intake.md) is independent of scene construction: inspect and register finished-video evidence through future Python intake/review services, reuse media validation/conversion, and leave Blender unopened. Optional scene links carry provenance only. An import-specific review contract must integrate with current Scene/Delivery/Metadata dependencies without forged jobs or loosened normal production guards. Blender operations remain MCP-only if separately needed; FFmpeg/FFprobe do not need Blender MCP. HD consumes the validated encoded 4K source and final text is reviewed per animation. No runtime service/route is added by this plan.

## Separate ready files and asymmetric output profiles

Latest [dual-aspect design](dual-aspect-presentations.md): one shared reviewed scene/revision generates two absent, independently hashed `.blend` snapshots inside one project: landscape 3840×2160/100% and portrait 1080×1920/100%, each with its own active camera and bound profile. The one MCP worker opens the selected exact file; direct portrait FHD has render lineage while landscape HD has encoded-landscape-4K conversion lineage. No automatic edit propagation between files, no required portrait 4K, and no metadata-only rerender. This supersedes earlier same-aspect 4K→HD requirements for portrait; no runtime backend/config/schema is changed here.
