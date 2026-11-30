# Implementation plan

Status: system implementation is explicitly authorized through Phase 8 (2026-11-29), with Adobe Stock as the first upload target. Actual production exit criteria remain pending where noted in the phase readiness reports. Dependency installation, deferred Blender production and real external actions retain their separate authorization/evidence boundaries.

## Phase 0 — specification (completed; interview revision 2026-11-29)

- **Objective:** Establish a consistent, reviewable system design.
- **Scope:** Read-only inspection and the 11 requested planning documents.
- **Dependencies:** User brief and current accessible workspace.
- **Required skills:** Architectural reasoning; read-only inspection of reusable skill guidance. No new production skills.
- **Deliverables:** README.md, AGENTS.md, and nine named docs; inventory, decisions, requirements and acceptance mapping.
- **Acceptance criteria:** R01–R24 addressed; all document links resolve; no production code/assets or installations; inspection limits explicit.
- **Test cases:** Document inventory, local-link check, unique required filenames, consistency review against brief.
- **Risks:** Unknown toolchain, asset availability, platform and rights requirements.
- **Exit criteria:** Planning checks pass, final report delivered, work stops for approval.

## Phase 1 — workspace and durable foundation

The ordered implementation backlog is [Phase 1 steps 1.1–1.8](phase-1.md). It includes the interview contracts for scoped revisions/presentations, versioned libraries and Master Keyword review. Steps 1.1–1.8 are implemented under explicit authorization; see [Phase 1 acceptance](phase-1-acceptance.md). Phase 2 subsequently received explicit capability-only authorization; see its implementation/acceptance reports.

- **Objective:** Establish safe deterministic local operations before creative production.
- **Scope:** Root/path guards, JSON config/catalog contracts, CLI/service entry, SQLite migrations/events/jobs, manifest projection, artifact registration, doctor, backup prototype and Git policy. No Blender production.
- **Dependencies:** Explicit Phase 1 implementation approval; choose Python baseline. Obtain separate approval before installing dependencies/tools.
- **Required skills:** stock-video-studio contract; existing skill-creator guidance when authoring its minimal implementation.
- **Deliverables:** Tested Python foundation, initial independent category/style/technique/motion catalogs, portable defaults, ignored local overrides, entry skill, Git exclusion review; LFS strategy remains pending, backup/restore instructions.
- **Acceptance criteria:** R01–R04, R09, R16, R19–R22 foundation; empty directories created only as needed; missing tools produce useful capability reports.
- **Test cases:** T01–T03, queue claim/restart subset of T11, T13, SQLite snapshot/restore subset of T14; relocating fixture workspace preserves paths.
- **Risks:** Path escapes, Windows naming/case issues, manifest/DB divergence, unintended secret logging.
- **Exit criteria:** Containment, no-clobber, DB migration/restore and state guards pass on current host; supported/tested OS matrix recorded.

## Phase 2 — concepts and verified references

Implemented under explicit authorization; the user selected capability-only acceptance with fixtures and actual production Reference still waiting. See [contracts](phase-2-concepts-references.md) and [acceptance](phase-2-acceptance.md). Phase 3 service implementation was subsequently authorized; its actual Blender/Tunnel acceptance remains blocked.

- **Objective:** Produce original, reproducible concepts with a verified practical reference before Blender.
- **Scope:** Director and reference-designer skills, exact/structured similarity checks, prompt recipes, manual import, optional interactive provider adapter, provenance, reference review gate. API/ComfyUI contract defined; concrete integrations only when configured and authorized.
- **Dependencies:** Phase 1 exit; provider/containment decision, supplied rights evidence and any cost authorization.
- **Required skills:** stock-video-studio, stock-video-director, stock-video-reference-designer; reusable imagegen capability when permitted.
- **Deliverables:** Cybersecurity concept, prompt/intake records, one verified reference if production reference creation/import is authorized; otherwise a tested waiting-input path using approved fixtures.
- **Acceptance criteria:** R05–R07, R12; missing image prevents project/master copy; one image per concept by default; no paid fallback.
- **Test cases:** T04–T05, reference part of T08; provider absent/unavailable, corrupted/manual non-PNG input, unresolved rights, exact duplicate reservation, restart while awaiting reference.
- **Risks:** Similarity heuristics overpromise novelty; built-in tool external staging; generated references too complex for Eevee.
- **Exit criteria:** An authorized actual MVP reference is verified, or the phase is explicitly accepted as capability-only with production still waiting; Blender production requires the verified actual reference regardless.

## Phase 3 — tunnel master and scene construction

Implementation/readiness was explicitly requested. [Template/Scene services](phase-3-templates-scenes.md) and protocol tests are implemented; [actual acceptance remains blocked](phase-3-readiness.md) because Blender, actual confirmed Reference and supplied source assets are unavailable. Do not mark the real-render exit criteria below complete. Later system/fixture phases were separately authorized while actual Blender work remains deferred.

- **Objective:** Create a reproducible original Eevee tunnel scene without altering masters.
- **Scope:** Inspect the user-supplied existing Tunnel .blend read-only before this phase, preserving source layout/rights/dependencies; adapt only an authorized copy and register a new immutable master version, template manifest/parameter schema, compatibility smoke test, project allocation, copied scene, deterministic periodic animation and dependency packaging.
- **Dependencies:** Phase 1 foundation, Phase 2 verified reference for actual production, approved Blender installation/setup if needed, compatible hardware; user supplies source .blend/textures before this phase, not Phase 1.
- **Required skills:** stock-video-studio, blender-director.
- **Deliverables:** Versioned tunnel master, licensed asset inventory, new production scene and manifest, baseline render capability report.
- **Acceptance criteria:** R08–R10; hash-stable master, no missing external assets, scene copied before editing, exact duration/FPS/loop plan recorded.
- **Test cases:** T06, scene-periodicity portion of T07; absent template, unsupported engine, scene collision, read-only master, relocated dependency smoke render.
- **Risks:** Eevee API differences, GPU/headless incompatibility, visually repetitive tunnel, non-periodic lighting/randomness.
- **Exit criteria:** Actual Tunnel scene opens and renders test frames; master unchanged; loop motion has a documented periodic strategy. Also construct small Object Reveal (start–end) and new procedural-scene probes for Phase 4 Preview acceptance; no final deliverables required for these probes.

## Phase 4 — previews, loop checks, and human approval

The user explicitly authorized [system/fixture implementation](phase-4-previews.md) before resuming deferred Phase 3 Blender work. [Actual Preview acceptance remains pending](phase-4-readiness.md); Scene/tool/reference dependencies below remain required. Phase 5 was separately authorized for system/fixture implementation; actual production dependencies remain.

- **Objective:** Prove the intended visual result and periodic motion before final render expense.
- **Scope:** Still/video previews, periodic endpoint/temporal measurements, validator skill, subjective review and mandatory approval binding. Decide any measurement-library dependency before installation.
- **Dependencies:** Phase 3 scene and FFmpeg/FFprobe capability; approved measurement thresholds and review process.
- **Required skills:** stock-video-studio, stock-video-renderer, stock-video-validator.
- **Deliverables:** preview.jpg, preview.mp4, validation report, repeat-play inspection evidence, approval or rejection with bound hashes.
- **Acceptance criteria:** R10–R12; technical failure blocks approval/render; stale approval is invalid; no duplicate endpoint frame in playback.
- **Test cases:** T07–T08; intentional seam jump, pause caused by duplicate endpoint, nonperiodic light/particle state, stale approval after changed seed/profile.
- **Risks:** Scalar metrics miss perceived seams; preview resolution hides detail artifacts; temporal rendering history varies.
- **Exit criteria:** Tunnel and both expansion probes have appropriate reviewed Previews. Before Tunnel full render, operator approves actual scene/profile and timing/storage estimate from bounded sample renders; offer alternatives if over budget.

## Phase 5 — final render, recovery, and HD conversion

System/fixture implementation is authorized and implemented in [delivery contracts](phase-5-render-delivery.md). [Actual native/HD acceptance](phase-5-readiness.md) remains pending while Blender work is postponed. Phases 6–8 were subsequently explicitly authorized for system/fixture implementation; actual exit gates remain required.

- **Objective:** Produce validated 4K and matching HD without loss of completed work.
- **Scope:** One local render worker, per-frame inventory, immutable attempt outputs, encode/full-decode validation, original-preserving HD downscale, converter skill, controlled interruption/resume.
- **Dependencies:** Phase 4 approval, selected delivery/color profile, capacity benchmark and encoding capabilities.
- **Required skills:** stock-video-studio, stock-video-renderer, stock-video-converter, stock-video-validator.
- **Deliverables:** Descriptively named 4K/HD files, frame inventory, technical properties, comparison/review report, durable render history.
- **Acceptance criteria:** R13, R16; expected frame count/timing, full decode, unchanged source hash, resumed missing frames only, no overwrite.
- **Test cases:** T09, T11; kill during render/encode, corrupt a copied fixture frame, alter scene key, insufficient space, cancel, output name collision, wrong color/range tags.
- **Risks:** Disk volume, thermal/runtime limits, codec/color mismatch, partial frame mistaken for valid output.
- **Exit criteria:** Both actual outputs pass technical/visual checks; interruption/resume proof recorded; no unexplained file changes.

## Phase 6 — metadata, policy, and local stock preparation (MVP exit)

[Metadata/preparation services](phase-6-metadata-preparation.md) are implemented. Actual MVP exit is pending; generic_prepared alone is not full checklist acceptance.

- **Objective:** Finish one complete Cybersecurity Tunnel Loop with approved generic metadata and local preparation.
- **Scope:** Metadata and publisher skills, final-video review, shared metadata.md, generic metadata approval and local preparation; platform profile/eligibility checks only when a target is selected, local readiness record, history finalization. No upload in MVP.
- **Dependencies:** Phase 5 validated outputs; generic metadata/rights review; platform selection and platform AI interpretation are dependencies only for platform-ready status.
- **Required skills:** stock-video-studio, stock-video-metadata, stock-video-publisher, stock-video-validator.
- **Deliverables:** Accurate English metadata, generic review evidence (plus profile evidence if a platform is chosen), versioned final validation report, local submission records and complete project/history.
- **Acceptance criteria:** R14–R18, R23; all MVP checklist items pass; unknown policy/rights blocks platform readiness; no automatic submission.
- **Test cases:** T10, local preparation portion of T12; irrelevant/over-limit keywords, stale profile, unsupported codec, mismatched metadata hash, wrong loop claim or AI disclosure.
- **Risks:** Rules change, unclear classification of AI-reference-only workflow, metadata hallucination, platform ineligibility.
- **Exit criteria:** All generic MVP checks pass for the actual Tunnel video; record generic_prepared. Platform readiness is a separate gated extension requiring chosen-platform checks before manual upload/submission.

## Phase 7 — batch, library expansion, and recovery hardening

[Batch/expansion/recovery systems](phase-7-batches-expansion.md) are implemented. Additional real masters remain unenabled until their own evidence passes; unrequested providers/migration remain unconfigured.

- **Objective:** Scale safely after one complete MVP is proven.
- **Scope:** Bounded batch requests, diversity/reservations, one-worker scheduling, remaining nine template types incrementally, concrete API/ComfyUI adapters as needed, restore drills, optional copy-based legacy migration.
- **Dependencies:** Phase 6 MVP exit; per-template feasibility/licenses; approved provider costs, dependencies, and separately approved migration inventory if applicable.
- **Required skills:** All applicable production skills; existing skill-creator guidance for scoped refinements.
- **Deliverables:** Batch reports, additional validated template versions, provider capability tests, recovered workspace proof, optional approved migration mapping.
- **Acceptance criteria:** R03, R08, R16, R20–R21; no duplicate exact concepts; blocked jobs isolated; no assumptions that smoke/morphing/transition behavior is identical to tunnel loops.
- **Test cases:** T02, T04, T11, T14–T15; duplicate batch members, provider outage/cost limit, restart across jobs, template-specific loops/non-loop labels, source hashes unchanged after copy.
- **Risks:** Near-duplicate spam, resource exhaustion, simulation baking complexity, license conflicts.
- **Exit criteria:** Bounded batches recover correctly; every enabled template/provider has its own acceptance evidence; restore drill passes.

## Phase 8 — manual upload preparation and outcome records

Latest user decision (2026-11-29): upload manually in Adobe Contributor Portal; retire SFTP/programmatic upload. [Manual preparation](phase-8-adobe-upload.md) retains local file/CSV packages and human-reported status records. No account/credential/client setup or automated upload/submission remains in scope.

- **Objective:** Give the user reviewed files/metadata for personal Portal upload and submission.
- **Scope:** Verified local copies, short descriptive CSV-compatible filenames, approved Title/Keywords export, exact package bindings and human-reported outcomes. Preserve originals and historical records.
- **Dependencies:** Phase 6 actual metadata/media/rights/policy readiness. The user handles the Portal account and external actions independently.
- **Deliverables:** Local manual upload package, UTF-8 CSV, inspectable file hashes and optional recorded Portal evidence.
- **Acceptance:** No network/client/account action during prepare/export/status; real transport execution is blocked; original bytes unchanged; reported submission never inferred automatically.
- **Tests:** Local package/CSV/status flow; retired CLI commands rejected; direct real/SFTP transports blocked before credential or process access; historical uncertainty remains readable.
- **Exit criteria:** Reviewable local package ready for the user's manual process; actual upload/submission recorded only when reported with evidence.

## Change control

Keep changes small enough to test against one phase objective. A failed exit gate is not permission to bypass it. Revise specifications and decision records when approved scope changes. Do not predict fixed delivery dates until dependency setup and the first actual render benchmark are known.


Blender transport update (2026-11-29): the user requires [MCP communication](blender-mcp.md). Server/add-on selection, guarded adapter migration and MCP acceptance are additional pending prerequisites. Earlier direct CLI/subprocess results do not prove MCP readiness; do not use them as a fallback. No installation, connection or actual Blender operation is authorized by this decision. Manual Upload remains unchanged.

## Next approved planning target — Template batches and unattended execution

The [Template-batch plan](batch-template-production.md) defines the operator-requested extension across Phases 2–7. Implement in this order only after implementation authorization: guarded MCP adapter/fixtures; frozen image intake and Template/still approval; pass-limited persistent local scheduling and selected render authorization; encoded-4K-only HD lineage, sequential metadata review and Title-based delivery copies; fixture acceptance then separately authorized real single-item and ten-item endurance/recovery acceptance. Preserve human final-delivery reviews. Existing Phase 7 fixtures do not certify leaving the computer running for real Blender batches. B01–B10 are planned acceptance cases, not executed tests. No installation or actual Blender work is authorized here.

## First-step MCP research result

See [server evaluation and ordered adapter/tests plan](blender-mcp-evaluation.md). Preferred development candidate: pinned djeada/blender-mcp-server local bridge, conditional on capability gaps. Next implementation proposal is backend/transport contracts and offline fixtures, then read-only adapter parsing/readiness; real transport and installation remain separate. M01–M14 are proposed tests, not results. Preserve native-render uncertainty and compositing safety gates before unattended queues.

Implementation update: [MCP steps 1–4](blender-mcp-contracts.md) deliver contracts, read-only SDK capture, typed Scene/save/still service injection and an exact still-before-motion approval gate. Step 1 retains 19 tests, Step 2 has 11, Step 3 has 4 and Step 4 adds 8 focused tests. The connected server lacks the typed bridge, so live mutation/render and production acceptance remain pending; broad execute-code is not used. The broader M01–M14 matrix is not marked complete by fixture integration.

## Manual website entry update

The latest delivery workflow supersedes CSV deliverables in earlier Phase 8/batch descriptions: prepare exact video bindings and copy-ready approved English Title/Description/Keywords in metadata.md. The operator uploads and fills website fields one file at a time. Do not generate CSV. Historical CSV implementations/tests remain unchanged; no code removal or runtime migration is implied.

## Legacy Blender intake and classification backlog

The user now requests support for older Blender animations, including unknown categories; see [legacy intake plan](legacy-blender-intake.md). This expands the optional Phase 7 migration design with an independently reviewable pre-project intake/classification path. Inventory planning need not wait for a complete production MVP, but actual reads/copies require supplied paths and explicit scope. Implementation order: offline intake/proposal/decision contracts; bounded inventory/copy guards; MCP diagnostic inspection after adapter acceptance; Category confirmation and guarded project/Template routing; fixture then separately authorized real acceptance. L01–L10 are planned cases, not executed tests. Do not weaken current non-null Project category validation or Reference/Preview/budget/metadata gates. No importer, schema migration, installation or Blender execution is authorized by the documentation request.

## Existing-render intake backlog — no automatic rerender

The [existing rendered video intake plan](existing-render-intake.md) adds a separate entry branch for finished animations: selected inventory/copy scope, existing-tool full-decode inspection and human delivery review, per-animation Category and Title/Keywords decisions, HD derived only from validated accepted encoded 4K, and local Title-based copies/metadata.md without CSV. Design offline intake/variant contracts first, then inventory/inspection, import-specific review/conversion integration and metadata/backup acceptance. Existing render/scene-based APIs cannot be satisfied by fabricated historical jobs or waived guards. V01–V12 are planned tests, not results. Actual file reads/copies/conversions and any later Blender edit/rerender require separate source/action scope; no automatic rerender or package installation.

## 16:9 and 9:16 planned extension in one project (2026-11-30)

The [dual-aspect contract](dual-aspect-presentations.md) expands the planned delivery scope beyond 16:9-only: shared animation/shot, separate cameras and still/motion approval rounds, explicitly selected per-Presentation render rows/budgets, two separately saved landscape-4K and portrait-FHD files; landscape HD from its accepted encoded 4K and portrait 1080×1920 directly rendered. Current services/defaults remain 16:9-only despite the more general data model. Implement capability/profile/guard changes coherently with MCP adapter integration, followed by offline A01–A12 and separately authorized real dual-aspect acceptance. Preserve one worker, no-bake scope, same-project exports and per-animation exact metadata review. No 1:1, multi-shot, dependency installation or Blender execution is authorized here.

## Revised delivery target: landscape 4K and direct portrait FHD

The latest [dual-aspect contract](dual-aspect-presentations.md) supersedes the earlier portrait 4K→HD design. Planned deliverables per complete animation are landscape 3840×2160, its converted 1920×1080, and directly rendered portrait 1080×1920. Save two separate absent render-ready `.blend` files with common source revision and independent camera/hash/profile/review bindings. Implement coherent direct-target vs derivative completion, snapshot/save verification, gates, frame recovery, metadata and backup changes only when authorized; current 16:9 runtime guards remain. Planned A01–A12 replace the earlier eleven-case aspect scope. No dependency/config/default/Blender changes occur in this documentation task.

## Per-job aspect suitability and required deliverables

Extend the [profile plan](dual-aspect-presentations.md) with landscape-only, portrait-only, independently rendered both, or landscape where buyer rotation is confirmed sufficient. Review the full actual video at usable 90°/270° directions, bind evidence and obtain the operator decision; then no portrait Blender/render/upload product is needed. This is downstream buyer use, not an operator-transform service or returned-video intake. Required files/completion remain local: landscape 4K and converted HD plus relevant reviews, never buyer purchase/rotation behavior. Unknown/unsuitable rotation needs an explicit scope decision. A01–A15 are planned checks; no runtime/config/schema changes or actual media operations occur.

## Landscape-first construction then per-member portrait decisions

The latest [batch sequence](batch-template-production.md#landscape-first-batch-ordering-latest-agreed-sequence) builds all selected landscape scenes/stills first, preserves human still approval, then completes landscape motion Previews for eligible members. Only then present each file/full clip for landscape-only, buyer-rotation-sufficient, separate portrait FHD or revise/defer decisions. Pending portrait classification does not block initial landscape construction. Selected portraits get their own ready files/Previews/decisions; final render waits for the explicit reviewed file list/budget. Planned B11–B13 and A16 cover this order and honest failure/shortfall reporting; no runtime code or profile guard is changed.
