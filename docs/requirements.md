# Requirements and traceability

Status: updated with accepted interview decisions on 2026-11-29. “Must” identifies a required production behavior; proposed defaults remain subject to approval. Phase allocations refer to [plan](plan.md). Tests refer to [validation](validation.md).

| ID | Requirement | Phase | Acceptance evidence |
| --- | --- | --- | --- |
| R01 | Keep all working code, catalogs, prompts, assets, projects, outputs, databases, jobs, logs, and submission records inside one workspace; portable relative paths | 1 | T01 containment and relocated-workspace checks |
| R02 | Modular monolith; Python deterministic automation; Codex Skills for creative reasoning; no MVP web UI | 1–2 | CLI/service contract review; no extra runtime services |
| R03 | Configure categories, subcategories, animation types, keyword libraries, and defaults through validated JSON | 1–2 | T02 add category without code changes |
| R04 | `stock-video-studio` is the primary production entry point and routes eight specialist skills without conflicting ownership | 2 | T03 routing and service guard tests |
| R05 | Generate an original concept and compare against history before committing to production | 2 | T04 exact and likely-similar cases with evidence |
| R06 | New concepts require a verified standalone reference; variants may copy the source with approved change list, major composition changes require a new reference; preserve provenance and wait if unavailable | 2 | T05 missing, corrupt, unsupported, and unverified reference gates |
| R07 | Analyze reference for Eevee feasibility, composition, materials, motion, loop plan, and originality; block Blender until verified | 2–3 | T05 and recorded operator confirmation |
| R08 | Maintain immutable versioned masters for ten specified animation types; copy into new production project before edits | 3, 7 | T06 master hash unchanged; MVP needs only tunnel master |
| R09 | One unique project per animation at `projects/<YYYYMM>/<id>-<slug>/`; required artifacts created only as stages complete | 1–6 | T01, T06, T10 artifact manifest |
| R10 | Create Eevee scenes via approved template/new-scene routes, still/video previews, loops and start–end clips; Cycles later | 3–4 | T07 visual/temporal evidence |
| R11 | Validate references, previews, visual quality, loop continuity, final technical properties, and metadata | 2–6 | T05, T07–T10; human judgments recorded separately |
| R12 | Require human approvals where configured; reference/consolidated-plan, new-script, Preview, render-budget and metadata gates apply | 2–4 | T08 absent, rejected, and stale approval cases |
| R13 | Render final video, derive Full HD from 4K when applicable, protect originals, verify actual outputs | 5 | T09 frame interruption, conversion, decode and properties |
| R14 | Generate English title/description/relevant ranked keywords from actual validated video; one metadata.md for HD/4K | 6 | T10 content/evidence and shared metadata checks |
| R15 | Include category, subcategory, animation type, descriptive filename, technical properties, loop status, AI disclosure, platform notes | 6 | T10 required-field and platform-profile checks |
| R16 | Durable history, duplicate detection, bounded batch queues, idempotent stages, retries, and resumable jobs | 1–7 | T04, T09, T11 crash/restart checks |
| R17 | Configurable platform-specific keyword limits, technical rules, rights and AI eligibility; rules tied to current official sources | 6 | T10 missing/stale/over-limit/unknown-policy cases |
| R18 | Prepare locally for the user to upload manually; no programmatic upload or automatic submission (latest user decision) | 6, 8 | T12 no network by default; upload never implies submission |
| R19 | Track source/skills/docs/config/catalogs/prompts/scripts/tests in Git; selective LFS; exclude production media/runtime/secrets | 1 | T13 ignore rules and LFS selection |
| R20 | Separate production backup and recoverable SQLite snapshots; test restore and relocation | 1, 7 | T14 integrity, artifact hash and restore rehearsal |
| R21 | Receive legacy Blender work under explicit selected-path scope; preserve originals and verified copy lineage; unknown Category stays in pre-project intake, proposals need human confirmation; no implicit migration or production gate waiver | 7 legacy extension (planned) | T15 and L01–L10 in legacy-blender-intake.md; source hashes, proposal bindings and approval impacts |
| R22 | Never delete existing files, overwrite protected media/scenes/references, modify masters, expose credentials, or install without approval | All | T01, T06, T12; code/command review |
| R23 | MVP demonstrates one complete Cybersecurity Tunnel Loop including HD/4K, history, metadata, and approved generic metadata/local preparation, plus Object Reveal and new procedural Preview probes | 2–6 | MVP checklist in validation.md |
| R24 | Phase 0 creates the 11 named documents only; no implementations, installed packages, media, or migration | 0 | Document inventory and workspace inspection |

## Existing-render requirement extension (planned)

R13/R14/R15/R18/R21/R22 additionally cover the [existing-render intake path](existing-render-intake.md): inspect selected finished videos without implicit Blender rerender, preserve unknown provenance and originals, derive HD exclusively from accepted validated encoded 4K, confirm Category and exact English Title/Keywords per animation, and prepare copy-ready metadata for manual website upload without CSV. V01–V12 trace this extension. No importer, changed Project validation, schema migration or actual media operation is implemented by this documentation update.

## Catalog contract

Category entries have stable `id`, English label, enabled flag, allowed animation-type IDs, subcategories, keyword-library references, and optional defaults. IDs use lowercase ASCII slugs; display labels may evolve without renaming existing project directories. Retired entries remain resolvable by historical projects. Unknown fields/IDs and invalid overrides fail with a specific error. Category and collection changes never relocate files. Category/motion availability and library approval are separate from executable template capability.

Planned category set (seed drafts; review Cybersecurity first, other categories may remain pending):

| ID | Label | ID | Label |
| --- | --- | --- | --- |
| digital-technology | Digital Technology | artificial-intelligence | Artificial Intelligence |
| cybersecurity | Cybersecurity | sci-fi | Sci-Fi |
| abstract-geometry | Abstract Geometry | waves-and-flow | Waves and Flow |
| smoke-and-fire | Smoke and Fire | particles-and-bokeh | Particles and Bokeh |
| liquid-and-fluid | Liquid and Fluid | luxury | Luxury |
| light-and-energy | Light and Energy | corporate | Corporate |
| space | Space | science-and-medical | Science and Medical |
| sustainability | Sustainability | finance | Finance |
| entertainment | Entertainment | seasonal | Seasonal |
| flags | Flags | audio-visualizer | Audio Visualizer |

Future category additions need configuration validation and suitable assets/templates, not a core architecture change. A new rendering algorithm may still require a template/script implementation; configuration alone cannot invent it.

## Project completeness

At generic MVP completion, the project contains project.json and concept.md; selected reference/prompt/analysis under references/; a versioned consolidated plan; copied dependencies; scene/settings under revisions/; presentation-bound previews, validation and approval records; 4K/HD videos together in exports/; immutable approved metadata payload and one metadata.md overview. Required logical artifacts remain, but their old flat filenames/locations are superseded by [architecture](architecture.md). Early stages legitimately lack later outputs; never create placeholders.

## Accepted extension requirements

| ID | Requirement | Phase | Acceptance evidence |
| --- | --- | --- | --- |
| R25 | Stable project/collection/source IDs; reviewable revisions, one-shot MVP and per-aspect camera/approval; shared vs specific dependency invalidation | 1, 3–5 | T16 |
| R26 | Versioned styles/assets/templates with exact copied provenance; library promotion/update requires user confirmation; new scripts confirmed before authoring | 1, 3–7 | T06, T16, T18 |
| R27 | Versioned Master Keywords by independent dimensions, preserved user sources, normalization review and per-term approval; pending terms excluded; job-only terms approved separately | 1–2, 6 | T17 |
| R28 | Two title proposals, short description, evidence-backed primary/supplementary keywords, selected ordered export, Thai review reasons and explicit metadata approval | 6 | T10, T17 |
| R29 | Generic metadata first; Adobe top-10 relevance/order rule is profile-specific and does not select a default platform | 6 | T17 |
| R30 | Sample-render budget approval, technical vs artistic checks and preview-only Object Reveal/procedural probes after Phase 1; .blend inspection deferred before Phase 3 | 3–5 | T18 |

## Nonfunctional targets

Paths and manifest data are portable across Windows/macOS; local production correctness is tested before claiming OS support. One worker bounds GPU contention. Every expensive stage checks tool capabilities, free space, and cancel/resume behavior. No render-speed or storage estimate is promised before benchmarking. Errors identify stage, reason, preserved artifacts, and the action needed to continue. Credentials never enter project manifests. See roadmap.md for proposed recovery targets and unresolved capacity decisions.

## Accepted Template-batch requirements (planned)

The [Template-batch contract](batch-template-production.md) extends R09/R12/R14–R16/R20 with frozen selected-image intake, immutable Template copies per animation, still approval before animation, motion approval before a selected render run, a local persistent one-worker queue with bounded authorization and safe recovery, HD exclusively from validated encoded 4K, sequential per-animation English metadata approval and new Title-based delivery copies. B01–B10 trace acceptance. These additions require future implementation/real acceptance; no autonomous approval, upload, installation or Blender launch is implied.

## Dual-aspect requirement extension (planned, 2026-11-30)

R09–R16 additionally cover [same-project 16:9/9:16 Presentations](dual-aspect-presentations.md): shared shot/motion, separate cameras/Previews and hash-bound human decisions, aspect-specific render budgets/queues and HD derived exclusively from validated encoded 4K of the same aspect. Common/aspect metadata is reviewed per animation; all outputs remain together with collision-safe aspect/resolution names. A01–A11 are planned evidence, not implementation results. 1:1 and multi-shot remain deferred; MCP-only and manual website upload without CSV are unchanged.

## Revised ready-file and resolution requirements (2026-11-30)

R09–R16 now plan two render-ready `.blend` files in one animation project: landscape 3840×2160/100% and portrait 1080×1920/100%, each with its own camera/profile/hash/Preview and approvals. Landscape HD must derive from accepted encoded landscape 4K; portrait FHD is directly rendered with no 4K/conversion dependency. Reconcile shared-source/manual-edit changes; no automatic synchronization or extra render targets. See revised [A01–A12](dual-aspect-presentations.md). This supersedes the blanket HD-from-4K/portrait-4K planning rule, not existing guard implementation; no installation or production is authorized.
