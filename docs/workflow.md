# Production workflow and resumability

Status: proposed. State vocabulary is authoritative here; entity fields are in [data model](data-model.md), checks in [validation](validation.md).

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
| 9 | Select master — blender-director | Exact compatible template version/hash and dependency inventory |
| 10 | Create project — Python | Unique project path, project ID, initial manifest; transfer intake evidence by copying |
| 11 | Copy master — Python | New scene.blend only if absent; master hash unchanged |
| 12 | Create scene/animation — blender-director + Python | Reviewed scene proposal, parameters/scripts/seeds; new scene revision on edits |
| 13 | Generate previews — renderer services | preview.jpg and preview.mp4 with scene/config hashes |
| 14 | Validate preview — validator | Technical measurements, temporal evidence and human quality assessment |
| 15 | Human approval — operator | Mandatory MVP preview approval bound to scene/preview/profile hashes |
| 16 | Render final — renderer | Resumable frame inventory, encoded final, full decode and technical/visual validation |
| 17 | Derive Full HD — converter | New HD output from validated 4K; matching frame timing and content |
| 18 | Generate English metadata — metadata | Actual-video review, title, description, ranked relevant keywords, properties and disclosure |
| 19 | Validate final outputs/package — validator | Reconfirm HD/4K, metadata, rights/disclosure and current selected platform rules |
| 20 | Prepare submission — publisher | Local readiness record/package manifest, no upload in MVP |
| 21 | Update history — Python | Completion event, artifact hashes, similarity descriptors, readiness status |

History starts at request creation and is updated transactionally at every stage, including failures; step 21 is finalization, not the first history write. No speculative metadata is represented as final. A technical render check precedes metadata; package validation after metadata checks the whole deliverable.

## State transitions

Happy path:

```text
requested → concept_ready → awaiting_reference → awaiting_reference_review
→ reference_verified → project_ready → preview_ready → awaiting_preview_approval
→ render_ready → rendered → converted → metadata_ready → validated → prepared
```

`requested` through `reference_verified` belong to the production request/intake. `project_ready` onward belong to the project, linked to that request. If the operator accepts an HD-only profile, `rendered` advances to `metadata_ready` with conversion explicitly recorded as not applicable; the 4K MVP requires `converted`.

Pending stage behavior:

| Condition | Result |
| --- | --- |
| No provider/image | Remain `awaiting_reference`; preserve prompt and provide import instructions |
| Image unverified or rights/feasibility unresolved | Remain `awaiting_reference_review`; no Blender operations |
| Reference rejected | New candidate attempt under same request, return to `awaiting_reference`; preserve prior candidate |
| Missing master or unsupported toolchain | `blocked` with `resume_from=reference_verified` and capability reason |
| Preview rejected/check failed | Preserve artifacts, create revised scene/preview siblings, return to `project_ready` |
| Missing preview approval | Remain `awaiting_preview_approval`; no final rendering |
| Stage process failure | Job `failed`; aggregate blocked at last completed milestone, with error and retryability |
| Operator cancels | Job `cancelled`; preserve artifacts; explicit resume or new request is required |
| Retryable outage/timeout | Bounded retries for safe operations; do not retry paid/remote side effects blindly |
| Content mismatch/new scene or profile | Invalidate dependent results/approvals and recompute from first affected stage |

`blocked` stores the last valid milestone and reason; it is not completion. Stage jobs have independent statuses `queued`, `running`, `waiting_input`, `succeeded`, `failed`, `cancelled`, and `interrupted`. A wait does not hold a database transaction or worker lease. Restart reconciles expired leases and verifies any surviving subprocess before marking a job interrupted; never launch a duplicate render merely because a timestamp expired.

## Idempotency and safe restart

A stage key is derived from project/request ID, stage name, canonicalized parameters, upstream artifact hashes, selected tool/template/provider versions, and relevant policy/profile versions. Each attempt has a unique ID and output location. Retrying the same key may reuse only outputs that exist, match recorded hashes/properties, and have successful validation. File existence or a stored `succeeded` flag alone is insufficient.

For frame rendering, inventory each expected frame with scene/profile key and decoded checksum. Render missing or invalid frames into a new attempt namespace; never replace an existing frame. Build a verified frame-index map for encoding. A different scene/seed/profile invalidates all downstream frame reuse. Atomic promotion/manifest updates mark complete artifacts only after process success and validation. A failed encoded output stays unselected; retry to a new filename.

Use an append-only stage event and SQLite transaction to record artifact selection/state. Filesystem and SQLite do not share a transaction: after a crash reconcile unselected artifacts and interrupted intents by checksum, adopt only verified matching artifacts with an event, otherwise leave them preserved and unselected. Rebuild manifest projections from committed database events. See data-model.md for recovery rules.

Batch production is later scope: expand into independent requests/project IDs, reserve concept signatures before reference costs, enforce diversity and explicit max count/budget, schedule one render worker, and apply all gates per project. One blocked project does not mark the batch successful or block unrelated ready projects.

## Human and external-action gates

Reference confirmation asserts that the chosen image is usable and its recorded rights/provenance are acceptable. Preview approval asserts that scene content/motion and proposed delivery profile are ready for final render. Approval records include operator identity, timestamp, decision, comments, and hashes; edits invalidate dependent approvals. Automated measurements cannot create human approvals.

After final validation, the publisher prepares files and notes locally. MVP status is `prepared`, not `uploaded` or `submitted`. Later upload requires explicit authorization for platform, account, exact artifact hashes, and intended draft/upload-only action. Changed file bytes invalidate upload authorization. Upload results live in separate submission records, not the production milestone chain.

Never automatically submit. A person performs final platform review and submission; the system may record a user-reported submission ID/time. An ambiguous upload outcome becomes `remote_status_unknown`, requiring reconciliation rather than an automatic retry. Local preparation, render approval, and an approved implementation phase do not authorize network publication.
