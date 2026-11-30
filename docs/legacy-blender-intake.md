# Legacy Blender intake and category review

Latest profile amendment (2026-11-30): [separate ready files](dual-aspect-presentations.md) use landscape 4K→HD and direct portrait 1080×1920. References below to required 4K/derived HD apply to landscape/conversion profiles, not an approved portrait FHD target. Existing portrait FHD can be reviewed without invented 4K/native-render history. Originals, per-animation approvals and no-CSV Manual Upload are unchanged.


Accepted planning update, 2026-11-29 (Asia/Bangkok). Support older user-created
Blender animations alongside new Template-based batches. This is a specification,
not an implemented importer, database migration or authorization to inspect/copy
actual files. No source path has been supplied for this work. Do not install,
connect MCP, open Blender or create production artifacts in this documentation
task. MCP-only and manual website upload one file at a time **without CSV** remain.

## Intake without a known category

An older animation can enter a pre-project intake record without a Category.
Use `classification_status=awaiting_category` (รอจัดหมวด) and
`confirmed_category_id=null`; do not invent an `uncategorized` catalog entry or
force Cybersecurity merely to satisfy existing project model validation. The
current Project/Intake APIs are not changed by this document and may require a
category. A future dedicated legacy intake contract must bridge that gap before
real import is possible. Do not insert invalid project rows or bypass validation.

Category, Motion, Visual Style and Technique remain independent. A neon tunnel
is not automatically Cybersecurity: abstract geometry with a forward camera
could instead support Abstract Geometry. A security subject/meaning needs actual
evidence, not the filename or a desired search term. Existing catalog categories
are candidates, not proof of approved Masters or production readiness.

## Staged operator workflow

| Stage | Evidence and action | Decision boundary |
| --- | --- | --- |
| Read-only inventory | On explicitly supplied paths, record selected `.blend` files, byte sizes, source hashes and observed timestamps; identify duplicates and supplied dependency lists without executing the files | Show a bounded inventory and copy/inspection proposal; no implicit migration or drive-wide scan |
| Verified intake copy | After explicit copy scope, allocate unique absent workspace paths, preserve bundle layout and verify source/copy hashes; record missing/changed files | Never move, rename, delete or write originals; changing source during copying blocks selection |
| Technical inspection | After separate actual MCP setup/inspection authorization, inspect a disposable copy, not the master/intake snapshot; record exact build/session/file identity, cameras, frames, animation, assets and inspection limits | Disable embedded autoexec; unresolved scripts/drivers/handlers, dependencies, add-ons or compatibility block the affected operation; no CLI/UI fallback |
| Diagnostic evidence | When authorized and feasible, produce new versioned camera stills and low-resolution motion Preview with scene/settings hashes | Diagnostic previews are inspection evidence, not approval of production or final-video claims; do not enable simulation/bake or new scripts implicitly |
| Category proposal | Show the preview/evidence, candidate stable category IDs/labels and Thai reasons, independent Motion/Style/Technique suggestions, uncertainties and catalog versions | User confirms, rejects or leaves this animation awaiting_category; show proposals per animation, with explicit selected-ID lists allowed for a group |
| Destination proposal | Recommend resume/edit an animation project, retain as an archived/reference item, or review as a reusable Template candidate | User selects the route; category confirmation does not publish a Template or authorize render |
| Production readiness | Map verified intake evidence into a valid request/project/revision without relocating source files; reconcile remaining concept/reference/rights/plan checks | Existing per-revision still/motion Preview, render-budget, final delivery and per-animation metadata approvals remain required |

Read-only inventory can identify files, but cannot determine visual content from
names alone. Dependency paths inside asset metadata are data, not permission to
scan other directories or fetch assets. External dependency reads/copies need
their own explicit source scope. Reject escaping symlinks/junctions and hardlink
aliases to protected originals for mutable copies; never turn an alias into a
working scene. A `.blend` file is not a sandbox, and autoexec disabling alone
does not certify every driver/add-on safe or every feature preserved.

If tools/assets are absent, keep the item inventoried with its inspection blocker
and unconfirmed classification. Do not demand a new image Reference simply to
list files, fabricate historical reference evidence or manufacture a completed
Concept. For any resumed/new production, reconcile the existing Concept/Reference
contract explicitly: new concepts still need a verified standalone Reference;
missing historical evidence remains unknown and must be resolved before a stage
that requires it. A technical diagnostic is never a blanket legacy exemption.

## Proposed logical records and independent statuses

These are **planned logical fields/statuses**, not implemented enums or a new
SQLite schema. Reuse versioned artifacts/decisions where suitable and design a
validated schema/upgrade separately if needed. Store durable records in the
workspace with portable paths; private external source locators remain local,
excluded from Git/shared logs. Example intake snapshot location, only when
actually authorized/used: `assets/intake/legacy/<intake-id>/source/`. Never create
empty scaffolds to match this path. Inspection/working copies get different
absent versioned paths; canonical source snapshots remain immutable.

- Identity/provenance: legacy intake/member ID, `origin=legacy-import`, source
  inventory/hash, copy binding, original filename, known creator/rights evidence,
  actual supplied tool versions and unknown fields explicitly marked unknown.
- Inspection: `not_inspected`, `inspection_blocked` or `inspected`; copied scene
  hash, tool/session identity, dependency inventory, reports/Preview hashes and
  limits. Category status does not imply inspection passed.
- Classification: `awaiting_category`, `category_proposed` or `category_confirmed`;
  proposal version/hash, candidate IDs/catalog versions, visual/production
  evidence, Thai reasons, unresolved questions and latest human decision. Rejected
  proposals remain in history while the item returns to awaiting_category.
- Assignment: nullable confirmed Category until human confirmation; separate
  Motion/Style/Technique candidates and decisions. Proposing a new Category creates
  a separate catalog review request, not an auto-enabled category or Keyword pack.
- Destination/readiness: selected route and linked request/project/revision or
  Template proposal IDs; missing rights/assets/reference/approval blockers remain
  independent. Files with the same hash are duplicate candidates, not grounds
  for deleting files; distinct animations remain distinct projects even in a set.

Confirmation binds the exact proposal, inspected scene/evidence hashes and catalog
version. Changed scene/preview evidence makes affected classification proposals
stale until reviewed; changed content also invalidates affected production and
metadata approvals. Keep all prior decisions. A category-only change does not
move/rename files or trigger render if the selected scene/video is unchanged; it
does trigger review of affected Keywords/metadata. Never silently update approved
metadata or export against unresolved classification/rights.

## Template and delivery boundaries

An existing `.blend` can resume as its own animation; do not fabricate a Template
origin if none is known. Record its actual legacy scene lineage. Publishing any
reusable master is a separate immutable Template/version proposal with dependency,
rights, parameter, compatibility and actual test evidence, followed by human
approval. It never edits the original or promotes every imported animation.

After explicit project/revision and render-set approval, eligible legacy projects
can join the same one-worker guarded MCP render queue as new work. Each retains
its own gates/budget; a proposed Category is not render authorization. Continue
only when the session and job are known safe; uncertain native operations pause
for reconciliation under the existing batch contract. Landscape HD is derived exclusively
from validated encoded landscape 4K, never a separate landscape HD render. Portrait
FHD is directly rendered at 1080×1920 from its own approved ready file. Missing
landscape 4K remains blocking for that delivery set; never upscale old HD to claim native 4K.

Generate Title/Description/Keywords from the actual final validated video and
approved relevant Master terms, not just the legacy filename/Category. Verified
3D and suitable VJ loop terms still require applicable evidence and the user's
per-animation review of exact English text/order. After approval create safe
Title-based delivery copies without renaming existing scene/video sources.
Provide one metadata.md overview with copy-ready text for HD/4K and exact video
bindings; no CSV. The user uploads, enters fields and submits on the website.

## Ordered implementation backlog (not authorized here)

1. Specify offline legacy intake records, nullable pre-project classification,
   versioned proposal/decision bindings and path/copy plan guards with fixtures.
2. Implement explicit inventory/verified-copy services and reviewable reports,
   keeping all original sources read-only and large binaries outside Git pending
   the approved LFS/backup strategy. No hidden asset discovery/downloads.
3. After MCP adapter capability acceptance, add diagnostic inspection/Preview
   integration for copied scenes; retain blockers and runtime unknowns honestly.
4. Add per-animation Category proposal/confirmation and impact reporting, then
   guarded project adoption or a separate Template candidate route.
5. Run offline L01–L10 first; actual one-file intake and later mixed legacy/new
   batch/backup recovery acceptance require separately authorized files/tools.

## Planned acceptance cases (not executed)

| ID | Required behavior |
| --- | --- |
| L01 | Unknown-category files can remain in pre-project intake with null Category; invalid Project/catalog IDs or invented approval rows are never created |
| L02 | Explicit selected-path inventory only; originals unchanged, changed-source race detected, duplicate hashes reported without deletion or automatic merge |
| L03 | Copy plan rejects occupied targets, traversal and escaping symlink/junction/hardlink aliases; preserves bundle layout/hashes and partial attempts |
| L04 | Missing MCP/assets/add-ons, unsafe embedded code or incompatible build produces an inspection blocker with limits; no autoexec, CLI/UI fallback or download |
| L05 | Unknown visual content stays awaiting_category; filename/neon/tunnel alone cannot confirm Cybersecurity; diagnostic evidence is bound to the inspected copy |
| L06 | Propose IDs/reasons, accept/reject/defer per animation; one member's confirmation cannot approve another or auto-enable a new Category/Master |
| L07 | Scene/evidence/catalog changes stale relevant decisions; a metadata-only reclassification preserves scene/video bytes and paths without render |
| L08 | Legacy project adoption does not fabricate historical Reference/Template lineage or waive production gates; Template promotion remains separate |
| L09 | Only approved exact ready-file revisions join render; uncertainty pauses safely; landscape HD traces to encoded landscape 4K and direct portrait FHD needs no conversion; final text review remains per animation |
| L10 | Intake/decisions/copies survive verified backup/restore with source provenance; restored jobs do not auto-run; local metadata preparation generates no CSV or external upload |

These cases do not claim existing importer, schema, CLI, AI classifier or real
Blender capability. This update changes planning documents only.

## Companion path for animations already rendered

If finished videos already exist, use [existing-render intake](existing-render-intake.md) first rather than opening/rebuilding the Blender scene. Inspect and review the original video, preserve optional source-scene links as provenance, derive landscape HD only from accepted encoded landscape 4K or review an existing portrait FHD target without demanding 4K, and confirm Category/Title/Keywords per animation. No automatic rerender is required or authorized. Missing historical evidence stays unknown; the future video-import path must not fabricate jobs/approvals to satisfy current production APIs. Both paths preserve originals, MCP-only for Blender and Manual Upload without CSV.

## Dual-aspect legacy project proposal

For an older scene that should deliver landscape and portrait, follow the [dual-aspect plan](dual-aspect-presentations.md): inspect via MCP only when authorized, preserve the original, then propose two cameras on new working copies within one project. Save separate landscape-4K and portrait-FHD ready files with still/motion/approval/budget evidence per Presentation. Only landscape HD has a 4K→HD conversion dependency. Category confirmation alone does not approve the added portrait composition, production or Template publication. This is a plan, not an executed migration.
