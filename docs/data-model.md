# Data model and artifact contracts

Status: logical persistence design; Phase 1.4 now implements pure hierarchy/impact contracts described in [implementation report](phase-1-4-projects.md). Phase 1.5 now implements the foundation SQLite/artifact repository and a committed project.json projection; see [repository report](phase-1-5-repository.md). Phase 1.6 adds an explicit backed-up workflow schema-2 migration, bound decisions/checks and job leases/impacts; see [workflow report](phase-1-6-workflow.md). Phase 1.7 CLI and Phase 1.8 local backup/restore are implemented. Phase 2 adds explicitly migrated schema-3 pre-project intake; see [Concept/Reference contracts](phase-2-concepts-references.md). Phase 3–5 guarded production services are implemented; actual media execution/acceptance remains pending while Blender work is deferred. Phase 0 created no production data.

## Sources of truth

SQLite in `runtime/studio.sqlite3` is authoritative for workflow milestones, queue claims, history, selected artifacts, approvals, and audit events. `project.json` is a portable projection of committed project data, including artifact paths/hashes and non-secret resolved settings. It allows inspection and disaster recovery but is not a competing job-state writer. Media files are authoritative bytes; database claims must be checked against those bytes before reuse. Catalog/config/profile versions are immutable inputs to an attempt.

Human-readable Markdown records content and review evidence. Version/hash those inputs when used in a job. Never reconstruct human approval or external submission certainty solely from the presence of files.

## SQLite entities

All identifiers use stable UUID strings unless a catalog/template version key is specified. All event times are UTC ISO-8601; store the workspace timezone and creation month separately. Foreign keys are enabled on every connection. Do not cascade-delete production history.

| Entity | Main fields | Relations / constraints |
| --- | --- | --- |
| schema_migrations | version, applied_at, application_version, checksum | Ordered, backup before migration; reject unsupported schema versions |
| batches | id, request_text, max_count, budget, created_at | Optional parent; one request per unique animation |
| production_requests | id, batch_id, intent_json, category_id, animation_type, concept_signature, milestone, blocked_reason, resume_from, version | Can exist before project allocation; optimistic version for state updates |
| concepts | id, request_id, revision, seed, text_path, text_hash, visual_descriptor_json, novelty_decision | Unique request/revision; similarity evidence links to existing projects |
| reference_candidates | id, request_id, concept_id, path, source_hash, normalized_hash, provenance_json, analysis_path/hash, status | `pending`, `review_required`, `verified`, `rejected`; single selected candidate per request |
| template_versions | template_id, version, path, sha256, blender_compatibility, parameters_schema, dependencies_json, license | Composite immutable ID/version; catalog registration references existing verified master |
| projects | id, request_id, relative_dir, slug, category_id, created_at, creation_month, timezone, milestone, selected_template, manifest_revision, event_sequence | Unique request/project and relative_dir; category may change; original project path remains stable |
| artifacts | id, request_id/project_id, kind, revision, path, sha256, size_bytes, created_at, attempt_id, parent_artifact_id, properties_json | One owning request/project; unique workspace path; immutable bytes; select active artifacts separately |
| project_selections | project_id, kind, artifact_id, selected_at, event_sequence | One selection per revision/shot/presentation/output role; resolution alone is not a unique role |
| jobs | id, owner_id, stage, stage_key, status, attempt_no, lease_owner, lease_expires_at, heartbeat, process_identity, error, retry_count | One active job per owner/stage_key; queue claim in short transaction |
| job_dependencies | job_id, prerequisite_job_id | Acyclic stage dependency graph; no hidden chat-only prerequisites |
| validation_runs | id, project_id/request_id, stage_key, input_hashes_json, check_version, profile_version, status, report_path/hash | `pass`, `fail`, `review_required`; immutable results tied to exact inputs |
| approvals | id, owner_id, gate, actor, decision, timestamp, bound_hashes_json, notes | Human approval/rejection; validity computed from current inputs |
| similarity_checks | id, concept_id/project_id, candidate_id, method_version, scores_json, decision, reviewer, evidence | Retain thresholds and exact comparison scope; evidence is not legal proof |
| events | id, owner_id, sequence, type, timestamp, payload_json | Append-only audit; unique owner/sequence; metadata must exclude secrets |
| submissions | id, project_id, platform_id, account_alias, profile_version, artifact_hashes, metadata_hash, status, authorization_id, remote_id, timestamps | Separate state per platform/package; no automatic transition to submitted |
| backup_runs | id, snapshot_path, manifest_path, snapshot_sequence, status, verified_at | No credentials; backups tracked without treating them as production artifacts |

Catalog content remains versioned JSON; projects store stable IDs and resolved snapshots/hashes for reproducibility. Do not create a second editable category table as an independent authority. Use indexes on job status/lease, creation time, concept signatures, artifact hashes, category/type, and submission platform/project. A unique signature reservation prevents simultaneous exact-duplicate batch concepts; keep superseded reservations/history rather than deleting them.

## Project manifest fields

`project.json` must include: `schema_version`, `project_id`, `request_id`, optional `batch_id`, UTC timestamps, workspace timezone/creation month, stable category/subcategory/type IDs, slug, milestone, last event sequence, concept revision/hash/seed, selected reference/provenance/verification IDs, optional template ID/version/hash (null for a newly constructed scene), scene selection/hash, toolchain versions, render/conversion profiles, artifact inventory and active selections, validation references, approval references, metadata reference, similarity summary, and per-platform record references.

Each artifact descriptor has `kind`, `relative_path`, `sha256`, `bytes`, `revision`, `created_at`, `stage_key`, `source_artifact_ids`, and relevant technical properties. Store workspace-relative paths, never absolute machine paths or secrets. A manifest can express a pending artifact as an absent selection; do not create fake files or fake success values.

`project.json` updates use a new sibling staging file then atomic managed-manifest replacement on the same filesystem. This limited replacement is for mutable system records, never protected media, scenes, or references. Keep previous manifest revisions as uniquely named records when changing selections. Validation reports under validation/ are immutable per-run JSON. metadata.md is a generated managed summary; preserve its old revision under a unique sibling name before updating, and retain the corresponding hashes/events. Metadata remains one active shared file for both HD/4K.

File paths follow the functional layout in [architecture](architecture.md): references/reference-v001.png, revisions/r001/scene.blend, previews/<revision>-<shot>-<aspect>.mp4, validation/<run-id>.json and exports/<stem>-<id>-<revision>-<aspect>-<resolution>.mp4. Use a new absent filename for every attempt/revision; never overwrite scenes/references/previews/finals. Manifest and metadata overview replacement are limited managed projections with preserved prior revisions. A materially different animation is a new project linked by collection/source IDs.

## Interview model additions

| Entity / contract | Required identity and behavior |
| --- | --- |
| collections / project_lineage | Stable collection IDs, source_project_id, source_revision_id and change rationale; no moving directories when membership changes |
| production_plans | Immutable version, proposed route, concept/reference, selected dependency versions, techniques, checks, aspects, budgets and material-change diff; user approval bound to exact inputs |
| revisions | project_id, revision_id, parent_revision_id, scene/settings/script artifact IDs, dependency snapshot and scope hashes |
| shots | revision_id, shot_id, clip_kind (loop/start_end), duration/FPS; one active shot for MVP |
| presentations | shot_id, aspect ID, camera/settings identity, preview and approval bindings; MVP 16:9 |
| output_profiles | presentation_id, resolution, codec/color settings, final artifact ID, measured properties; multiple resolutions per presentation |
| dependencies / scope_edges | Immutable source library ID/version/hash, copied path/hash, affected scopes; provenance and license records |
| frame_inventory | revision/shot/presentation/stage key, frame index, checksum/decode validation, attempt artifact; no blind reuse based only on existence |
| budget_estimates | sample settings/frame evidence, timing/storage estimate and uncertainty, budget thresholds, confirmed scope/profile; changes invalidate affected render authorization |
| metadata_versions | immutable payload artifact, common scope, aspect/platform overrides, candidate and selected ordered terms, library provenance, user edits, approvals and exact video bindings |
| keyword_reviews | source/draft/pack versions, per-term completeness, accepted/returned decisions, rationale and approver; library payloads live in versioned JSON, not a second editable DB authority |
| impact_reports | changed source/scope, affected downstream artifacts/approvals and preserved unaffected evidence, pending decisions and export blocks |

Implement only exercised foundation entities in Phase 1; defer production-specific tables/adapters to their phases. Reserve future bake cache descriptors (input/toolchain hashes, dependencies/status) without claiming simulation support.

Approval scopes include reference, consolidated plan, new-script authorization, artistic exception, preview, render budget, metadata, library promotion/update and keyword Master review. Reused references/metadata never inherit source-project approval. Reference lineage includes source hash/copy, proposed changes, fresh confirmation and major-composition decision.

## Reference provenance and AI use

Record source mode, provider/model/version if known, remote request ID, prompt text/hash, seed/settings if available, generation/import timestamps, source location alias, original/normalized file hashes, transformations, creator, rights/license evidence, and selected verification/analysis. Unknown fields remain explicitly unknown rather than invented.

Keep distinct AI-use fields: concept assistance, reference generation, code assistance, generated pixels/audio/assets in final video, and actual embedded reference use. For each platform, record `disclosure_status` (`required`, `not_required`, `review_required`), reason/source, reviewer/date, and eligibility (`eligible`, `ineligible`, `review_required`). Internal “AI used” is not a universal platform classification. A reference's license and visual feasibility are separate checks.

## Validation and metadata contracts

`validation.json`: schema version, run IDs, stage, input hashes, tool/check/profile versions, actual properties, each check's result/measurement/threshold/evidence, human review notes, loop status, unresolved issues, and aggregate result. No boolean pass may hide a `review_required` item.

`metadata.md`: English title and description; relevant ordered English keywords; category/subcategory/type; descriptive basename and actual variant filenames; a technical-properties row per HD/4K output; seamless-loop status/evidence; AI use and platform disclosure decisions; platform-specific notes and policy-version references. Store the immutable full payload as a metadata version artifact; the database indexes selected versions and approval state. Markdown is a readable projection of the selected payload, not another authoring authority. See [metadata contract](metadata.md). Metadata revision selection/hash binds the final package record.

Platform profile JSON: profile/schema version, platform ID, checked-at date, official source URLs, review owner, technical constraints, keyword minimum/maximum only where actually specified, ordering rules, AI policy/disclosure interpretation, rights/release rules, upload capability, and disabled automatic submission. Unset required limits block target-platform readiness; no invented default limit. Platform records reference project outputs rather than creating extra working copies outside the workspace.

## Transaction and recovery rules

Allocate paths with exclusive creation; database constraints alone do not protect files. Record a stage intent and key before subprocess execution. Write to uniquely named partial output within runtime or the owning project; hash, decode/check, then promote to an absent immutable destination under a lock/no-clobber operation. Commit artifact selections, stage success, and event in one SQLite transaction. Update manifest projection afterward with its committed event sequence.

If the process dies before the database commit, the orphan file remains preserved and unselected. Reconciliation can adopt it only after matching stage key and revalidation. If commit succeeds but manifest update fails, regenerate the manifest from committed events. Unknown files remain untouched and reported. If the database is lost, restore a verified snapshot first; manifest-based reconstruction creates recovery-review records and revalidates artifacts. It never recreates approvals or assumes an upload failed/succeeded.

Use SQLite on a local filesystem. WAL may be enabled after tests establish it works with the host setup; no live database in cloud-synced/network folders. Back up with a consistent SQLite snapshot, not a main-file-only live copy. Restore procedure and retention proposals are in roadmap.md.

## Implemented Phase 2 pre-project records

Schema 3 reuses foundation requests, and adds concepts/signature reservations, concept_decisions, reference_prompts, reference_candidates, reference_analyses, reference_reviews, reference_selections, intake_files and intake_events. These are the implemented counterparts of the logical pre-project entities above; no duplicate production_requests authority is created. Current request state is derived from immutable records/current concept and selected-reference pointer. All files are hash-registered under runtime/intake before project allocation. See the Phase 2 report for exact contracts and trusted-local review limitations.

## Phase 3 scene plans and assembly

No schema 4 is introduced. Immutable scene plans/combined approvals use schema-3 intake_files/intake_events; template versions use concrete immutable execution manifests. Allocation registers the existing Project/Revision/Shot/Presentation/planned Output hierarchy only after current Reference/plan confirmation. Variants freeze source revision/collection linkage. A technical scene job records known output copies through existing artifact intents, checks and results; its explicit phase-3-technical-v001 report can retain visual=review_required for later Preview validation. Other jobs do not inherit that exemption. See [contracts](phase-3-templates-scenes.md).

## Phase 4 Preview packages and review records

Schema 3 is reused without a new migration. Preview jobs bind Scene/presentation/round/profile. Registered video/still/frame/diagnostic artifacts, validation reports and preview.json form one immutable package. Human review is a separate immutable artifact bound to package hash and current scope; latest review can reject a previously approved package. Completion and future render Preview-gate bindings check it. Profile proposals/evidence and absent-only approved ID/version records live under runtime/intake and are covered by existing backup policy. Metadata-only scope reuse does not reconstruct or fabricate approvals.


## Phase 5 frame and delivery records

Existing schema-3 artifact intents/registered artifacts and workflow_frames store render inventory with frame-index roles and bound validation reports. Immutable sample/estimate, delivery-report, video and human-review artifacts carry profile/tool/input identities; no duplicate authority or schema migration is introduced. Frame intent reconciliation only accepts known verified intents. Delivery profiles under runtime/intake are included in existing backup inventory. See [Phase 5 contracts](phase-5-render-delivery.md).


## Phase 6–8 concrete persistence

Schema 3 is unchanged. Metadata packages/reports/reviews/holds/overview intents/preference proposals and approvals, local preparations, upload copies/requests/events/CSV mappings use existing guarded artifacts/selections. Historical English approval is separate from current technical file binding. Batch definitions/member events use the intake file registry under a batch request. Platform/account/expansion definitions are immutable versioned workspace files covered by backup inventory. Credentials remain external. No secret material is stored in manifests or event payloads. Current state is derived from verified artifacts and latest decisions, preserving old approvals and remote uncertainty.


Current upload policy (2026-11-29): the user uploads/submits manually in Adobe Contributor Portal. SFTP/programmatic transport and its account/authorization CLI routes are retired. Local metadata/video/CSV preparation and human-reported outcome records remain active; historical code/receipts are retained. See [manual upload contract](phase-8-adobe-upload.md).

## Proposed Template-batch evidence extension

The [batch contract](batch-template-production.md) requires frozen image inventory/member mappings; Template/component hashes; still and motion review bindings; pass-limited run authorization with ordered member/revision/profile hashes, budgets and retry/deadline limits; worker/session ownership and recovery evidence; encoded-4K-to-HD lineage; sequential metadata review position; and Title-based copy/CSV mappings. Reuse existing versioned artifacts/jobs/decisions where possible. These are pending logical requirements, not an implemented schema migration or new state enums. Re-evaluate affected approvals on manual `.blend` changes; no dependency on mutable filenames for identity.

## Planned legacy intake classification records

The [legacy intake contract](legacy-blender-intake.md) proposes a pre-project legacy item with origin/source-copy hashes and local source locator, independently tracked inspection status, classification_status (awaiting_category/category_proposed/category_confirmed), nullable confirmed_category_id, immutable evidence-bound candidate proposals/Thai reasons/catalog versions and human decisions. Track Motion/Style/Technique separately, destination links, unresolved rights/assets/reference and approval impacts. These are logical requirements only: no nullable-category change to existing Project/Request classes, database schema migration or CLI route is implemented. Pending items must not be inserted as invalid projects or given invented IDs. External source locators stay local, outside tracked/shared payloads; working artifact paths stay workspace-relative. Category-only confirmed changes preserve physical project/asset paths and trigger affected metadata review, not automatic render.

## Proposed existing-render intake records

The [existing-render contract](existing-render-intake.md) proposes origin=existing-render-import, immutable source/copy video hashes and local source locators, nullable optional legacy scene association, video_review_pending/blocked/review evidence, measured technical properties, separate encoded-dimensions/native-provenance facts, independent Category proposals/decisions and exact final text review. Variant relationships bind accepted encoded 4K to converted HD, tool/profile/hash and comparison evidence; unknown legacy HD lineage remains unknown. No scene hash, successful render job or historical approval is fabricated. Pending/null-category items remain outside validated Project allocation until a future import contract is implemented. This is not a schema migration or runtime enum change. External locators stay local; video artifacts remain workspace-relative and preserved.

## Planned dual-aspect evidence and variant bindings

The revised [dual-aspect plan](dual-aspect-presentations.md) links a common reviewed source revision to distinct render-ready landscape-4K and portrait-FHD `.blend` artifacts. Record each file hash, camera, Presentation, saved width/height/100% scale, job/profile/dependency bindings and separate still/motion/final decisions. Proposed lineage distinguishes directly rendered targets from converted derivatives: landscape 3840×2160→1920×1080 uses encoded-video source lineage, while portrait 1080×1920 is directly rendered with no source 4K/conversion job. No synthetic converted state or absent 4K record is created. Shared edits require affected snapshots to be regenerated/reviewed; one-file edits never silently propagate. These are logical requirements, not a schema migration or a loosened guard. Current production support remains unchanged pending implementation/acceptance.

## Planned aspect selection and suitability fields

Distinguish Template supported-aspect assessment, selected_aspects, actual-video buyer_rotation_assessment, tested directions, evidence/hash/reasons/limits, operator confirmation and required-output list. The buyer_rotation_sufficient strategy is not an output artifact or conversion job: it authorizes omitting a separate portrait product after review while delivering landscape 4K→HD only. No buyer-return artifact, purchase or remote event is required. Changed scene/video evidence stales the assessment; metadata cannot imply a supplied portrait file. These are logical planning fields, not implemented schema/enums, migrations or an automated transform capability.

## Planned landscape-pass and portrait-review cursor

The future batch definition tracks the frozen member count/IDs, landscape scene/still-pass outcomes, still decisions, eligible landscape motion-Preview outcomes and per-member portrait decision cursor separately. Portrait method can remain pending during landscape construction; that is not a missing landscape gate or a fabricated landscape success. Failures remain visible and cannot count toward completed requested files. Only a confirmed independent-portrait selection allocates a portrait ready-file/approval scope. Keep final render-set authorization separate from pass completion; no actual schema/enums or automatic runner is implemented here.
