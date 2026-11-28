# Architecture

Status: proposed modular monolith. No modules, skills, or directories below are implemented in Phase 0.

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
  C --> B[Blender CLI and approved Blender Python]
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
| concepts / references | Similarity evidence, provider contracts, provenance, feasibility records | Rendering unverified references |
| templates / blender | Template compatibility, immutable copy, scene parameters, Blender subprocesses | Modifying a master or accepting embedded scripts blindly |
| validation | Deterministic measurements and structured human judgments | Approving its own subjective failures |
| media | Encoding, probing, full decode, HD conversion, filenames | Replacing source videos |
| metadata / platforms | Render-grounded metadata, profile validation, local records; later upload adapter | Automatic submission |
| jobs | Claims, retries, cancellation, reconciliation, resume | Separate implementation of stage rules |

`src/.../blender_scripts/` contains scripts executed using Blender's bundled Python. The host Python process does not import `bpy`. `scripts/` is limited to thin operator/maintenance wrappers; reusable logic stays in the package. CLI commands proposed for implementation include `doctor`, `plan`, `reference import`, `preview`, `approve`, `render`, `resume`, `convert`, `metadata`, `prepare`, `history`, and later `batch`/`upload`. They do not exist yet. Each production command uses the same entry-point orchestration and service prerequisites.

## Skill contracts

Future locations are `.agents/skills/<name>/SKILL.md`. Keep project-only behavior here; reuse installed capabilities instead of copying provider code. Skill routing does not bypass file guards, reference gates, or approval requirements.

| Skill | Trigger / responsibility | Inputs → outputs | Boundary |
| --- | --- | --- | --- |
| stock-video-studio | Primary entry for all production requests; interpret, route, coordinate, explain waits | Request + state → validated production intent and next stage | Python alone commits state and tool execution; no creative duplication |
| stock-video-director | Original concept, category, animation type, novelty rationale, batch diversity | Intent + catalog + history candidates → concept specification, seed, similarity decisions | No reference generation or scene execution |
| stock-video-reference-designer | Practical Eevee prompt, generation/import coordination, reference analysis/provenance | Concept + provider capability → prompt, standalone image candidate, analysis and verification evidence | Reuse imagegen if available; no automatic approval or Blender work |
| blender-director | Template selection, scene/animation plan, approved Blender parameters/scripts | Verified reference + compatible master → reproducible scene proposal and preview request | Never edit masters or overwrite scenes; not quality approver |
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
| prompts/ | Reusable concept/reference/metadata prompt recipes; per-project prompts live in project |
| projects/ | One directory per animation, including all deliverable resolutions |
| src/ | Monolith source and Blender scripts |
| platforms/ | Versioned policy profiles; ignored `<platform>/records/<project-id>/` readiness/upload/submission records |
| scripts/ | Operator wrappers and maintenance tools |
| tests/ | Focused behavioral/integration fixtures and acceptance cases |
| runtime/ | `studio.sqlite3`, job attempt logs, `intake/<request-id>/`, frame caches, scratch, SQLite snapshots and backup staging |

Create only directories needed for an implemented feature or active job. `runtime/` is not disposable as a whole: it contains the authoritative database and history. Frame caches are reproducible but retained unless an operator explicitly authorizes cleanup.

Example complete project (proposed, not generated):

```text
projects/cybersecurity/202611/<uuid>-encrypted-light-tunnel/
  project.json
  concept.md
  reference-prompt.md
  reference.png
  reference-analysis.md
  scene.blend
  preview.jpg
  preview.mp4
  validation.json
  encrypted-light-tunnel-loop-<short-id>-4k.mp4
  encrypted-light-tunnel-loop-<short-id>-hd.mp4
  metadata.md
```

Use full UUIDs for directory uniqueness and a collision-checked short suffix for descriptive filenames. `YYYYMM` derives from creation time in configured workspace timezone (proposed Asia/Bangkok); retain it on relocation. Database timestamps are UTC. No resolution-specific subdirectories. Optional scene/preview revisions are siblings; temporary render frames belong in runtime and remain associated with the project.

## Reference-provider abstraction

Capabilities: `manual`, `interactive_chatgpt`, `api`, `comfyui`. Each declares supported sizes/formats, availability, cost/budget requirement, provenance fields, output transport, and workspace-containment capability. The generic contract is request → pending/completed/failed result, with request ID and artifact descriptors. Remote providers that support polling may add status lookup; manual/interactive completion is operator-delivered rather than a fictional API call.

1. Write one concept and reference prompt to `runtime/intake/<request-id>/` before allocating a production project.
2. Select an explicitly configured provider; do not silently fall back to a paid API.
3. Import/copy one standalone candidate into a unique workspace path, validate decoding and provenance, and analyze practical Eevee implementation.
4. Operator confirms the reference for MVP. Only then create the project, copy the verified image as `reference.png`, and copy the compatible master as a new `scene.blend`.
5. Missing provider/image leaves `awaiting_reference`; uncertain rights or feasibility leaves `awaiting_reference_review`. No template copy or Blender scene construction proceeds.

Preserve original input bytes and hash. Normalize a non-PNG import to a new PNG without replacing the original; record transformation and both hashes. A corrupt or multi-panel/contact-sheet candidate is not verified. More than one candidate is allowed only as an explicit revision/variation request, with independent provenance and selection.

The built-in generation tool may first write outside this workspace. Under strict containment use manual import or a provider configured to write inside it. Enabling built-in staging/copy requires explicit approval of that limited external-staging exception; do not treat it as an external production workspace. Store the approved copy inside the workspace and never depend on an external generated path.

## Templates and extensibility

Catalog IDs: `tunnel-loop`, `wave-loop`, `particle-flow`, `floating-objects`, `radial-rotation`, `morphing`, `pattern-loop`, `smoke-and-energy`, `audio-waveform`, `transition-effects`. Only tunnel-loop is required in the first MVP. Audio waveform may use synthetic/cleared amplitude data; transitions may be intentionally non-looping and must never be mislabeled seamless. Smoke/energy simulations need bake and loop feasibility review before implementation.

Template manifest: stable ID, immutable semantic version, file SHA-256, supported Blender build/engine, exposed parameter schema, loop strategy, expected dependencies, author/license, resource budget, and validation evidence. Resolve exact versions, not “latest.” Hash before and after use. Produce new master versions only through a separate authorized authoring workflow; a production job never saves to a master. New categories and policy profiles are data additions; new animation techniques or providers add focused adapters behind existing contracts.
