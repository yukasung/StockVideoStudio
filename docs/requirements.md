# Requirements and traceability

Status: Phase 0 proposal. “Must” identifies a required production behavior; proposed defaults remain subject to approval. Phase allocations refer to [plan](plan.md). Tests refer to [validation](validation.md).

| ID | Requirement | Phase | Acceptance evidence |
| --- | --- | --- | --- |
| R01 | Keep all working code, catalogs, prompts, assets, projects, outputs, databases, jobs, logs, and submission records inside one workspace; portable relative paths | 1 | T01 containment and relocated-workspace checks |
| R02 | Modular monolith; Python deterministic automation; Codex Skills for creative reasoning; no MVP web UI | 1–2 | CLI/service contract review; no extra runtime services |
| R03 | Configure categories, subcategories, animation types, keyword libraries, and defaults through validated JSON | 1–2 | T02 add category without code changes |
| R04 | `stock-video-studio` is the primary production entry point and routes eight specialist skills without conflicting ownership | 2 | T03 routing and service guard tests |
| R05 | Generate an original concept and compare against history before committing to production | 2 | T04 exact and likely-similar cases with evidence |
| R06 | Generate/import exactly one standalone reference per concept by default; save prompt and wait if no provider; record provenance and rights | 2 | T05 missing, corrupt, unsupported, and unverified reference gates |
| R07 | Analyze reference for Eevee feasibility, composition, materials, motion, loop plan, and originality; block Blender until verified | 2–3 | T05 and recorded operator confirmation |
| R08 | Maintain immutable versioned masters for ten specified animation types; copy into new production project before edits | 3, 7 | T06 master hash unchanged; MVP needs only tunnel master |
| R09 | One unique project per animation at `projects/<category>/<YYYYMM>/<id>-<slug>/`; required artifacts created only as stages complete | 1–6 | T01, T06, T10 artifact manifest |
| R10 | Create Eevee scenes, deterministic animation, still/video previews, and seamless loops | 3–4 | T07 visual/temporal evidence |
| R11 | Validate references, previews, visual quality, loop continuity, final technical properties, and metadata | 2–6 | T05, T07–T10; human judgments recorded separately |
| R12 | Require human approvals where configured; MVP reference and preview gates are mandatory | 2–4 | T08 absent, rejected, and stale approval cases |
| R13 | Render final video, derive Full HD from 4K when applicable, protect originals, verify actual outputs | 5 | T09 frame interruption, conversion, decode and properties |
| R14 | Generate English title/description/relevant ranked keywords from actual validated video; one metadata.md for HD/4K | 6 | T10 content/evidence and shared metadata checks |
| R15 | Include category, subcategory, animation type, descriptive filename, technical properties, loop status, AI disclosure, platform notes | 6 | T10 required-field and platform-profile checks |
| R16 | Durable history, duplicate detection, bounded batch queues, idempotent stages, retries, and resumable jobs | 1–7 | T04, T09, T11 crash/restart checks |
| R17 | Configurable platform-specific keyword limits, technical rules, rights and AI eligibility; rules tied to current official sources | 6 | T10 missing/stale/over-limit/unknown-policy cases |
| R18 | Prepare locally; controlled upload only with specific authorization; never automatically submit | 6, 8 | T12 no network by default; upload never implies submission |
| R19 | Track source/skills/docs/config/catalogs/prompts/scripts/tests in Git; selective LFS; exclude production media/runtime/secrets | 1 | T13 ignore rules and LFS selection |
| R20 | Separate production backup and recoverable SQLite snapshots; test restore and relocation | 1, 7 | T14 integrity, artifact hash and restore rehearsal |
| R21 | Inspect/migrate legacy assets only under approved scope; copy rather than alter source; no migration in Phase 0 | 7 optional | T15 source hashes and dry-run plan |
| R22 | Never delete existing files, overwrite protected media/scenes/references, modify masters, expose credentials, or install without approval | All | T01, T06, T12; code/command review |
| R23 | MVP demonstrates one complete Cybersecurity Tunnel Loop including HD/4K, history, metadata, and local submission preparation | 2–6 | MVP checklist in validation.md |
| R24 | Phase 0 creates the 11 named documents only; no implementations, installed packages, media, or migration | 0 | Document inventory and workspace inspection |

## Catalog contract

Category entries have stable `id`, English label, enabled flag, allowed animation-type IDs, subcategories, keyword-library references, and optional defaults. IDs use lowercase ASCII slugs; display labels may evolve without renaming existing project directories. Retired entries remain resolvable by historical projects. Unknown fields/IDs and invalid overrides fail with a specific error. Never create freeform category directories before catalog validation.

Initial category set:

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
| flags | Flags | | |

Future category additions need configuration validation and suitable assets/templates, not a core architecture change. A new rendering algorithm may still require a template/script implementation; configuration alone cannot invent it.

## Project completeness

At completion the project contains `project.json`, `concept.md`, `reference-prompt.md`, `reference.png`, `reference-analysis.md`, `scene.blend`, `preview.jpg`, `preview.mp4`, `validation.json`, descriptive final video file(s), an HD file when rendering 4K, and one `metadata.md`. Early stages may legitimately lack later artifacts. The original required names remain available; later revisions use siblings and manifest pointers as defined in data-model.md.

## Nonfunctional targets

Paths and manifest data are portable across Windows/macOS; local production correctness is tested before claiming OS support. One worker bounds GPU contention. Every expensive stage checks tool capabilities, free space, and cancel/resume behavior. No render-speed or storage estimate is promised before benchmarking. Errors identify stage, reason, preserved artifacts, and the action needed to continue. Credentials never enter project manifests. See roadmap.md for proposed recovery targets and unresolved capacity decisions.
