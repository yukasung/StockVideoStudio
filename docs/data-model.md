# Data model and artifact contracts

Status: logical design only. No SQL, database, schemas, or example production files are created in Phase 0.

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
| projects | id, request_id, relative_dir, slug, category_id, created_at, creation_month, timezone, milestone, selected_template, manifest_revision, event_sequence | Unique request/project and relative_dir; original category/path remains stable |
| artifacts | id, request_id/project_id, kind, revision, path, sha256, size_bytes, created_at, attempt_id, parent_artifact_id, properties_json | One owning request/project; unique workspace path; immutable bytes; select active artifacts separately |
| project_selections | project_id, kind, artifact_id, selected_at, event_sequence | One current artifact per logical role; variant roles include final_4k and final_hd |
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

`project.json` must include: `schema_version`, `project_id`, `request_id`, optional `batch_id`, UTC timestamps, workspace timezone/creation month, stable category/subcategory/type IDs, slug, milestone, last event sequence, concept revision/hash/seed, selected reference/provenance/verification IDs, template ID/version/hash, scene selection/hash, toolchain versions, render/conversion profiles, artifact inventory and active selections, validation references, approval references, metadata reference, similarity summary, and per-platform record references.

Each artifact descriptor has `kind`, `relative_path`, `sha256`, `bytes`, `revision`, `created_at`, `stage_key`, `source_artifact_ids`, and relevant technical properties. Store workspace-relative paths, never absolute machine paths or secrets. A manifest can express a pending artifact as an absent selection; do not create fake files or fake success values.

`project.json` updates use a new sibling staging file then atomic managed-manifest replacement on the same filesystem. This limited replacement is for mutable system records, never protected media, scenes, or references. Keep previous manifest revisions as uniquely named records when changing selections. Canonical human-readable `validation.json` and `metadata.md` are generated managed summaries; archive their old revision under unique sibling names before updating, and retain the corresponding hashes/events. Metadata remains one active shared file for both HD/4K.

The first scene/reference/previews use `scene.blend`, `reference.png`, `preview.jpg`, `preview.mp4`. Never overwrite them. Later selections use `scene-r002.blend`, `reference-r002.png`, `preview-r002.jpg`, `preview-r002.mp4`, etc., and manifest pointers identify current artifacts. A replaced reference invalidates scene/preview/render approvals and results; retain original provenance. Filename collision checks precede creation; no overwrite flags. Original imported media stays intact. A materially different animation/concept is a new project, not just a scene revision.

## Reference provenance and AI use

Record source mode, provider/model/version if known, remote request ID, prompt text/hash, seed/settings if available, generation/import timestamps, source location alias, original/normalized file hashes, transformations, creator, rights/license evidence, and selected verification/analysis. Unknown fields remain explicitly unknown rather than invented.

Keep distinct AI-use fields: concept assistance, reference generation, code assistance, generated pixels/audio/assets in final video, and actual embedded reference use. For each platform, record `disclosure_status` (`required`, `not_required`, `review_required`), reason/source, reviewer/date, and eligibility (`eligible`, `ineligible`, `review_required`). Internal “AI used” is not a universal platform classification. A reference's license and visual feasibility are separate checks.

## Validation and metadata contracts

`validation.json`: schema version, run IDs, stage, input hashes, tool/check/profile versions, actual properties, each check's result/measurement/threshold/evidence, human review notes, loop status, unresolved issues, and aggregate result. No boolean pass may hide a `review_required` item.

`metadata.md`: English title and description; relevant ordered English keywords; category/subcategory/type; descriptive basename and actual variant filenames; a technical-properties row per HD/4K output; seamless-loop status/evidence; AI use and platform disclosure decisions; platform-specific notes and policy-version references. Store a normalized metadata representation in the database for validation/export; Markdown is its readable projection. Metadata revision selection/hash binds the final package record.

Platform profile JSON: profile/schema version, platform ID, checked-at date, official source URLs, review owner, technical constraints, keyword minimum/maximum only where actually specified, ordering rules, AI policy/disclosure interpretation, rights/release rules, upload capability, and disabled automatic submission. Unset required limits block target-platform readiness; no invented default limit. Platform records reference project outputs rather than creating extra working copies outside the workspace.

## Transaction and recovery rules

Allocate paths with exclusive creation; database constraints alone do not protect files. Record a stage intent and key before subprocess execution. Write to uniquely named partial output within runtime or the owning project; hash, decode/check, then promote to an absent immutable destination under a lock/no-clobber operation. Commit artifact selections, stage success, and event in one SQLite transaction. Update manifest projection afterward with its committed event sequence.

If the process dies before the database commit, the orphan file remains preserved and unselected. Reconciliation can adopt it only after matching stage key and revalidation. If commit succeeds but manifest update fails, regenerate the manifest from committed events. Unknown files remain untouched and reported. If the database is lost, restore a verified snapshot first; manifest-based reconstruction creates recovery-review records and revalidates artifacts. It never recreates approvals or assumes an upload failed/succeeded.

Use SQLite on a local filesystem. WAL may be enabled after tests establish it works with the host setup; no live database in cloud-synced/network folders. Back up with a consistent SQLite snapshot, not a main-file-only live copy. Restore procedure and retention proposals are in roadmap.md.
