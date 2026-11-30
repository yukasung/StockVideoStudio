# Production workflow and resumability

Status: production workflow specification; Phase 1.6 now implements foundation job/gate services (see [implementation report](phase-1-6-workflow.md)). No production executors exist. State vocabulary is authoritative here; entity fields are in [data model](data-model.md), checks in [validation](validation.md).

## Complete workflow

| Step | Work / owner | Durable evidence and gate |
| --- | --- | --- |
| 1 | Interpret request — studio | Validated intent, scope, requested variants, unresolved inputs |
| 2 | Select category — director | Stable enabled catalog ID and subcategory |
| 3 | Select animation type — director | Supported type and feasible loop/delivery intent |
| 4 | Generate original concept — director | Concept, seed, composition/palette/motion rationale |
| 5 | Check history — Python + director | Exact signature and similarity candidates; reject or review before continuing |
| 6 | Generate reference prompt — reference-designer | Standalone image prompt with Eevee constraints, no logos/text, provenance request |
| 7 | Generate/import image — reference provider | One candidate by default, decoded image, source hash, generation/import provenance |
| 8 | Analyze image — reference-designer / validator | Feasibility, originality comparison, rights and human reference confirmation |
| 9 | Propose consolidated plan — studio/director | Template or new-scene route, versioned style/assets, checks, aspects and budgets; user confirms plan and any new-script scope |
| 10 | Create project — Python | Unique project path, project ID, initial manifest; transfer intake evidence by copying |
| 11 | Copy dependencies — Python | Template route copies immutable master; new-scene route uses approved components/scripts without a fabricated template; record every source version/hash |
| 12 | Create scene/animation — blender-director + Python | Reviewed scene proposal, parameters/scripts/seeds; new scene revision on edits |
| 13 | Generate previews — renderer services | preview.jpg and preview.mp4 with scene/config hashes |
| 14 | Validate preview — validator | Technical measurements, temporal evidence and human quality assessment |
| 15 | Human approvals — operator | Preview approval per presentation plus sample-render timing/storage estimate and budget confirmation before full render; offer alternatives if over budget |
| 16 | Render final — renderer | Resumable frame inventory, encoded final, full decode and technical/visual validation |
| 17 | Derive Full HD — converter | New HD output from validated 4K; matching frame timing and content |
| 18 | Generate English metadata — metadata | Actual-video review, title, description, ranked relevant keywords, properties and disclosure |
| 19 | Validate final outputs/package — validator | Reconfirm HD/4K, approved generic metadata and rights; apply current platform rules only for selected-platform readiness |
| 20 | Prepare submission — publisher | Local readiness record/package manifest, no upload in MVP |
| 21 | Update history — Python | Completion event, artifact hashes, similarity descriptors, readiness status |

History starts at request creation and is updated transactionally at every stage, including failures; step 21 is finalization, not the first history write. No speculative metadata is represented as final. A technical render check precedes metadata; package validation after metadata checks the whole deliverable.

## State transitions

Happy path:

```text
requested → concept_ready → awaiting_reference → awaiting_reference_review
→ reference_verified → awaiting_plan_approval → project_ready → preview_ready
→ awaiting_preview_approval → awaiting_render_budget_approval → render_ready
→ rendered → converted → metadata_ready → awaiting_metadata_approval → generic_prepared
→ validated → prepared
```

`requested` through `awaiting_plan_approval` belong to the production request/intake. `project_ready` onward belong to the project, linked to that request. The latest planned delivery profiles require landscape 4K followed by its converted HD, plus directly rendered portrait 1080×1920 from a separate ready file in the same project. Portrait conversion is not applicable by approved profile, not a fabricated completed job. Existing state/runtime guards have not been extended to this path; see [profile contract](dual-aspect-presentations.md).

Pending stage behavior:

| Condition | Result |
| --- | --- |
| No provider/image | Remain `awaiting_reference`; preserve prompt and provide import instructions |
| Image unverified or rights/feasibility unresolved | Remain `awaiting_reference_review`; no Blender operations |
| Reference rejected | New candidate attempt under same request, return to `awaiting_reference`; preserve prior candidate |
| Missing master on template route or unsupported toolchain | `blocked` with `resume_from=reference_verified` and capability reason |
| Preview rejected/check failed | Preserve artifacts, create revised scene/preview siblings, return to `project_ready` |
| Missing preview approval | Remain `awaiting_preview_approval`; no final rendering |
| Stage process failure | Job `failed`; aggregate blocked at last completed milestone, with error and retryability |
| Operator cancels | Job `cancelled`; preserve artifacts; explicit resume or new request is required |
| Retryable outage/timeout | Bounded retries for safe operations; do not retry paid/remote side effects blindly |
| Content mismatch/new scene or profile | Invalidate dependent results/approvals and recompute from first affected stage |

`blocked` stores the last valid milestone and reason; it is not completion. Stage jobs have independent statuses `queued`, `running`, `waiting_input`, `succeeded`, `failed`, `cancelled`, and `interrupted`. A wait does not hold a database transaction or worker lease. Restart reconciles expired leases and verifies any surviving subprocess before marking a job interrupted; never launch a duplicate render merely because a timestamp expired.

## Idempotency and safe restart

A stage key is derived from project/request ID, stage name, canonicalized parameters, upstream artifact hashes, selected tool/template/provider versions, and relevant policy/profile versions. Each attempt has a unique ID and output location. Retrying the same key may reuse only outputs that exist, match recorded hashes/properties, and have successful validation. File existence or a stored `succeeded` flag alone is insufficient.

For frame rendering, inventory each expected frame with scene/profile key and decoded checksum. Render missing or invalid frames into a new attempt namespace; never replace an existing frame. Build a verified frame-index map for encoding. A change to shared scene/seed inputs invalidates dependent presentations; aspect-camera or output-profile changes invalidate only their proven scope. Use scope keys and full provenance, conservatively invalidating when independence cannot be verified. Atomic promotion/manifest updates mark complete artifacts only after process success and validation. A failed encoded output stays unselected; retry to a new filename.

Use an append-only stage event and SQLite transaction to record artifact selection/state. Filesystem and SQLite do not share a transaction: after a crash reconcile unselected artifacts and interrupted intents by checksum, adopt only verified matching artifacts with an event, otherwise leave them preserved and unselected. Rebuild manifest projections from committed database events. See data-model.md for recovery rules.

The accepted [Template-batch workflow](batch-template-production.md) builds all eligible members by pass: Template scene/still construction → explicit still review → animation/motion Preview construction → explicit motion review → separately authorized sequential 4K render queue. Existing bounded batch services do not yet implement this full persistent unattended runner. Apply all per-member gates; isolate member failures only when the shared worker/session is safe. Shared uncertainty pauses the queue. One blocked project does not mark the batch successful.

## Human and external-action gates

Reference confirmation asserts that the chosen image is usable and its recorded rights/provenance are acceptable. Preview approval asserts that scene content/motion and proposed delivery profile are ready for final render. Approval records include operator identity, timestamp, decision, comments, and hashes; edits invalidate dependent approvals. Automated measurements cannot create human approvals.

After final validation, the publisher prepares files and notes locally. Initial generic MVP status is `generic_prepared`, not platform-ready. Only after a platform is selected and all its rules pass may `validated` → `prepared` occur; neither means uploaded/submitted. Later upload requires explicit authorization for platform, account, exact artifact hashes, and intended draft/upload-only action. Changed file bytes invalidate upload authorization. Upload results live in separate submission records, not the production milestone chain.

Never automatically submit. A person performs final platform review and submission; the system may record a user-reported submission ID/time. An ambiguous upload outcome becomes `remote_status_unknown`, requiring reconciliation rather than an automatic retry. Local preparation, render approval, and an approved implementation phase do not authorize network publication.

## Revised gates and state scope

Stages apply to a revision and its selected delivery presentations. Project milestone is a summary only: it must not mark all aspects approved because one passed. Frame/preview/approval bindings include revision, shot, presentation, settings and dependency keys. Render samples are authorized as bounded estimation work; final render requires both Preview and estimate/budget confirmation. If estimates exceed budget, offer lower complexity/quality alternatives and require approval of the changed plan; do not silently reduce quality.

Reference confirmation may be combined with the consolidated plan review. New concepts need a verified standalone reference; variants may copy a verified source reference with explicit changes and fresh confirmation. Major composition changes require a new reference. Plan changes require approval only of materially affected portions, with a new complete plan version preserving the audit trail.

New-script authorization precedes authoring, review and testing on a scene copy. Artistic exceptions cannot waive technical failures. Actual .blend inspection is deferred until before Phase 3; no source execution or migration occurs in this documentation task.

Generic metadata has its own human approval gate as specified in [metadata](metadata.md). Missing/unknown platform eligibility does not block generic drafting, but always blocks platform-ready preparation. Known false factual claims block metadata export. A metadata-only revision never triggers rendering. Library changes generate reviewable impact reports; never silently update project copies/text.

## Phase 2 implementation status

[Concept/Reference intake](phase-2-concepts-references.md) implements pre-project concept versions, exact reservations/structured similarity, persisted provider waiting/handoff, copied reference attempts, analysis and hash-bound human review in schema 3. Actual production Reference remains waiting under user-selected capability-only acceptance. reference_verified does not execute a scene or authorize Phase 3. Existing foundation register/scene guards recheck selected intake evidence.

## Phase 3 technical assembly boundary

[Phase 3 services](phase-3-templates-scenes.md) add combined-plan confirmation, immutable master publication and one explicitly targeted scene-job claim. Only the bound phase-3-technical-v001 scene assembly contract can complete mandatory technical checks with visual=review_required. It does not create a human visual approval or waive Preview/render gates; all other stages retain their existing rules. Actual Blender/Tunnel acceptance remains blocked; no Phase 4 starts automatically.

## Phase 4 package/review implementation

[Phase 4 services](phase-4-previews.md) validate supplied Preview media with existing FFprobe/FFmpeg, register immutable packages/reports, pause for exact human review and bind completion/downstream Preview gates to that record. Calibration is versioned with frozen evidence; fixture profiles cannot validate production media through the public inspector. Later rejection/hash/scope changes invalidate reuse; budget approval remains separate. Actual Blender work is postponed and generation/real Preview acceptance remains waiting.


## Phase 5 render/recovery/review

The typed Phase 5 sample contract may complete with visual review unresolved solely for resource estimation. Render requires current Phase 4 human Preview approval plus exact Preview/budget gate decisions. Render and convert pause after technical checks; both finish/cache reuse require the latest matching human delivery review. Known frame intents can be reconciled; invalid frames and encode attempts receive new paths. Generic stages receive no new approval exemption. See [delivery contracts](phase-5-render-delivery.md).


## Phase 6–8 evidence and external boundary

Metadata jobs require approved native/HD bindings and exact human English/order review; Workflow finish/cache checks enforce the bound review. Generic/platform preparation is an immutable local-preparation artifact with its own status, not a fabricated generic prepare-job success. Approved preference proposals are distinct from job edits. Batches only dispatch existing services; each claims its exact job and retains all gates. Upload state is a hash-registered immutable event ledger: authorized → sending → transferred_pending_portal/unknown → human reconciliation. A recovered sending record is unknown and cannot be resent. Submission can only be recorded as an externally human-observed status; there is no automated submission path. See [contracts](phase-8-adobe-upload.md).


Current upload policy (2026-11-29): the user uploads/submits manually in Adobe Contributor Portal. SFTP/programmatic transport and its account/authorization CLI routes are retired. Local metadata/video/CSV preparation and human-reported outcome records remain active; historical code/receipts are retained. See [manual upload contract](phase-8-adobe-upload.md).

## Accepted Template-batch update

[Template-batch production](batch-template-production.md) governs the new operator workflow: immutable selected-image intake, Template copies, real-scene still approval before animation, full-set motion review before releasing a render subset, one local persistent worker with bounded authorization/recovery, 4K-video-only HD lineage, and sequential per-animation metadata review. Proposed pass/review labels are not implemented state enums. Final human delivery reviews remain required; technical completion is not approval. MCP-only and Manual Upload remain mandatory. No production or implementation is authorized by this specification update.

## Legacy Blender branch before project allocation

Use the [legacy intake/classification workflow](legacy-blender-intake.md) for supplied older animations: explicit-path inventory → separately authorized verified copy → authorized MCP inspection/diagnostic evidence → per-animation Category proposal and human confirmation → selected project/Template/reference route. Awaiting Category is a pre-project state; it is not a new enabled category. Inspection status, classification and production readiness are independent. Preserve unknown provenance and original bytes; do not fabricate missing Reference or Template lineage. Classification approval never authorizes rendering or promotes a master. Current state enums/services are unchanged; all new labels and L01–L10 remain planned.

## Existing-video entry branch

[Already rendered videos](existing-render-intake.md) enter a proposed video_review_pending intake, with independent awaiting_category when needed. Inspect the supplied video itself using existing media tools, not a newly rendered replacement; optional `.blend` links do not authorize opening Blender. After technical/full-clip human review and Category confirmation, explicitly authorized HD conversion consumes the accepted encoded 4K. Review exact Title/Description/Keywords one animation at a time, then prepare new safe delivery copies and copy-ready metadata.md for manual website entry without CSV. No retrospective Concept/Reference/render/budget evidence is invented. A future import-specific review contract must integrate with existing services; this planned branch does not bypass current guards or change implemented states.

## Dual-aspect review and delivery workflow

[16:9 and 9:16 in one project](dual-aspect-presentations.md) is the new planned delivery extension. Plan both camera compositions; generate/approve stills per Presentation before affected animation work, then full-motion Previews, per-aspect sample/budget decisions and exact render selections. Each full-size video/HD review binds the same Presentation's lineage. One approved aspect can proceed while another waits; project/batch summaries must show partial readiness. Shared edits re-evaluate both scopes, while camera-only reuse requires verified equivalence. Metadata review remains per animation with explicit common/aspect overrides; manual website upload without CSV. No runtime state/guard change is implemented in this documentation update.

## Direct portrait FHD workflow revision

Save two immutable render-ready file selections per reviewed source revision: landscape 4K and portrait FHD, with independent camera/Preview/budget/final review hashes. Dispatch the exact saved camera and effective dimensions/percentage; a profile mismatch blocks rather than silently changing the file. Landscape 4K→HD still requires source approval and conversion comparison. Portrait directly rendered FHD is the native target with no 4K/converted prerequisite. A future implementation must model this branch coherently without bypassing existing guards. See [latest dual-aspect plan](dual-aspect-presentations.md), including A01–A12.

## Aspect choice after landscape batch construction

Buyer rotation has two planned checkpoints: full motion Preview before authorizing the final render set (provisional scope decision), then actual final landscape 4K and delivered HD before metadata approval/preparation (exact final-file decision). Failed final suitability pauses the claim/preparation for an explicit scope/correction decision, never automatic portrait rendering. Existing rendered videos use intake review and subsequent HD review instead of rerendering. Still images alone cannot establish motion/loop suitability. See [checkpoint details](dual-aspect-presentations.md#two-review-checkpoints-for-buyer-rotation).

First build the landscape scene/still batch, retain still approvals before animation, and complete eligible landscape motion Previews. Then review one member at a time to record landscape-only, buyer-rotation-sufficient, independent portrait or pending/revision scope; no portrait choice is required before the initial landscape construction pass. Assess the full animation at recorded usable 90°/270° directions and obtain the operator's bound confirmation before deciding no portrait product is needed. The buyer may rotate a purchased landscape video outside the system; no returned-video task, portrait file/job or buyer action is required for completion. If unsuitable/unknown, keep the choice pending and propose independent portrait or landscape-only. Changed scene/video invalidates affected assessment; metadata describes actual supplied files, never an unsupplied vertical product.
