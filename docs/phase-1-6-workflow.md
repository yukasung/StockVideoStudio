# Phase 1.6 — stage gates, decisions and recoverable jobs

Implemented under explicit authorization, 2026-11-29. Standard library only. No package installation, Phase 1.7 operator CLI/Skill, production media executor, image provider or live renderer added. Actual workspace runtime/studio.sqlite3 remains absent: all DB/migration execution was in isolated test fixtures. No commit/push performed.

## Explicit schema migration

`Workflow.install(repository, quiesced=True)` is a database migration, not a dependency installer. The caller must stop all other writers. It first verifies schema 1, creates a uniquely named consistent SQLite backup under runtime/migrations/, verifies backup integrity/foreign keys/version, then atomically applies version-2 workflow DDL, checksum/history and user_version. Opening a repository never migrates it; Workflow(repository) requires an installed version 2. Repository now accepts exactly the verified version-1 or version-2 history.

Failures retain backup/attempt data, roll back version-2 DDL and leave schema 1 usable. Repeated installation or unconfirmed quiescence is rejected. No automatically selected backup destination outside the workspace. Maintenance quiescence is an operator/caller contract, not an OS lock controlling arbitrary programs; do not migrate a database while other clients write to it. Backups here are migration protection, not the full Phase 1.8 backup/restore system.

New tables: workflow_jobs, immutable workflow_dependencies/decisions/checks/impacts/frames, mutable workflow_results and workflow_gate_epochs. Existing immutable creation approvals and artifact/event tables remain intact. workflow_jobs has an exact-key uniqueness constraint and a partial unique index permitting only one running worker across the database. Job definition/origin/key remain stable through service APIs; claim/status/effective revision change transactionally. History is preserved in audit/check/decision rows rather than deletion.

## Supported stage contracts

| Stage | Scope | Required prerequisite stages | Claim-time human gates | Bound inputs → checked output |
| --- | --- | --- | --- | --- |
| scene | revision | none | reference, plan | concept/reference/plan → scene |
| new-script | revision | none | plan, new-script | plan/proposal → script |
| preview | presentation | scene | none | scene → preview |
| sample | presentation | preview | none | scene/preview → estimate |
| render | presentation | preview, sample | preview, budget | scene/preview/estimate → video |
| convert | output | render | none | video → video |
| metadata | presentation | render | none | video → metadata |
| prepare | output | metadata, render; convert also required for reduced resolution | metadata | video/metadata → package |

`enqueue(project_id, stage=..., scope_id=..., inputs=..., parameters=..., versions=..., dependencies=...)` validates known stage/scope, exact named path/hash input bindings, nonempty tool/library/check versions, parameters and project/scope-correct prerequisite IDs. A scene marked requires_new_script must include its authorized new-script prerequisite. Unknown upload/submit stages are rejected. Inputs must exist and match their hashes; no automatic paid provider or software download is attempted.

Keys hash project/stage/scope, relevant model fingerprints and canonical inputs/parameters/versions/dependency IDs. Same key returns the original job; changed inputs require explicit new planning rather than silently changing its key. Credentials are not job parameters (known sensitive field names are rejected); callers must never supply secrets disguised as ordinary values. The service does not read/dump environment variables.

Claim rechecks current inputs, prerequisite succeeded results, actual registered result/check-file hashes and applicable human decisions. Generated inputs must match prerequisite output descriptors. Sample/render scene inputs must agree with Preview; render scene/Preview must agree with the sample estimate. Reduced-resolution prepare requires its own output-scoped conversion prerequisite, so an HD package cannot merely point to the native 4K result. Codec/format/duration/pixel/rights checks are still responsibilities of real validation adapters, not inferred from filenames or stage labels.

These are orchestration contracts only. No stage function executes Blender, FFmpeg, a script, metadata generation or network publication. Pre-project concept/reference acquisition still uses request/intake and repository creation evidence until the Phase 2 adapters exist. Jobs are created only for registered projects. Foundation tests exercise synthetic scope graphs, not production enablement of future 9:16/multi-shot/Cycles/simulation.

## Decisions and validation evidence

`review_binding(job_id, gate)` exposes the exact confirmation fingerprint. `decide(..., actor, decision='approved'|'rejected', reason, confirmed_binding)` requires exact current binding and stores an immutable human decision. This trusted local API does not authenticate the user; the future operator surface must obtain real consent. No automated validator creates human approvals.

Reference/plan/new-script/budget gates bind the planned job context. Budget also binds current delivery profiles and an invalidation epoch. Preview confirmation binds the exact scene/Preview and presentation inputs; a new estimate alone can reuse identical Preview approval while still requiring new budget confirmation. Metadata confirmation binds actual text-artifact bytes and presentation/content context; identical common text can serve HD/4K without another text approval, while each package still gets independent technical checks. Rejection/changed content makes applicable confirmation unusable. Unrelated jobs/projects cannot reuse a binding.

`record_checks(job, token, technical_pass=bool, visual='pass'|'fail'|'review_required', report_artifact=..., outputs=...)` accepts only registered, intact, same-job/key/scope artifacts, including a validation-report artifact. It binds exact output IDs and the current claim token. `finish(job, token)` rechecks prerequisites/gates/results and requires technical pass plus visual pass or an explicit artistic-exception decision. Technical failure cannot receive a waiver. Artistic exceptions bind the exact check/report; new checks invalidate that exception. A resumed attempt cannot complete with prior-attempt checks.

This is evidence bookkeeping: report bytes are preserved and hashed, but the service does not itself decode video, evaluate Python syntax, prove originality or inspect every frame. technical_pass/visual and scope verification must come from competent adapters/human review. A synthetic test report is not production validation. Lower-level repository selections are registered bytes, not permission to render/publish: consumers must use successful validated workflow results and freshness checks.

## Claim, cancel and resume

- `claim(worker, process_identity=..., lease_seconds=...)` runs in BEGIN IMMEDIATE, enforcing one running worker and fresh UUID claim token per attempt. No automatic process is spawned. Missing/rejected/stale inputs or prerequisites become waiting_input with a persisted reason and audit event; no lease/transaction remains held while waiting. Another ready project can be considered when candidates are merely waiting.
- `heartbeat(job, token)` renews a running claim. Expiry alone does not fence a possibly live process: while the persisted claim is still active its matching owner can heartbeat; no second worker can claim concurrently.
- `cancel(job, actor, reason)` immediately cancels queued/waiting/failed/interrupted work. Running work remains running with cancel_requested=1 until the worker stops its process and calls acknowledge_cancel, or recovery confirms it dead. Finish/check/frame actions are blocked after cancellation request. This service does not kill an arbitrary PID.
- `recover_expired(job, probe=...)` uses a caller-supplied bounded probe on persisted process identity. alive/unknown retain the running claim; only confirmed dead transitions to interrupted (or cancelled if cancellation was requested), clearing ownership. No automatic requeue, no PID-only assumption and no busy-loop retry.
- `resume(job, actor=...)` explicitly requeues cancelled/interrupted/failed/waiting jobs only when inputs/context still match. New claim increments attempt and gives a new token; stale-token heartbeat/check/finish/fail operations are rejected. Successful cached jobs are reused only after result/check/gate/hash verification. If inputs are unchanged but cached outputs are missing/corrupt, an explicit resume requests a rebuild attempt; old bytes/checks remain preserved and new outputs must use absent paths. Changed-input or invalidated jobs need a new plan/key.

A persisted process identity should contain host/birth/nonce information sufficient for a reliable adapter; this module does not provide a universal OS process probe. An unknown remote/OS state is not permission to launch duplicate work. Process stop/acknowledgment is a trusted worker contract. Existing write-once artifact guards still protect paths if a stale process writes outside the workflow protocol, but raw repository APIs are not an authorization sandbox.

## Frames and revision impacts

`record_frame` requires active render token, current valid inputs, index within shot frame count and registered intact frame/report artifacts bound to that job key/scope. Records append rather than overwrite. `reusable_frames` rechecks signature and both hashes, returns only valid frame indices, skips corrupt/missing records and can select an older valid attempt for the same key. Retries preserve old files; actual decode/loop validation and encoding are Phase 5 adapters. Tests use text bytes deliberately, not fake valid video frames.

`apply_revision(after, scopes_verified=False)` persists the next model snapshot and Phase 1.4 impact report in one transaction, refusing revision changes while any worker remains running. Affected jobs become invalidated; unaffected jobs retain results/decisions with a new effective-revision pointer. Metadata-only changes do not invalidate render jobs. Verified camera-only changes affect only that presentation; unverified whole-scene changes conservatively invalidate all dependent frame work. Output-profile changes invalidate convert/package scopes and stale budget approval without throwing away intact native frames/text. Changed revisions never overwrite old files or automatically grant approvals.

Version-2 repositories require this method rather than direct Repository.add_revision, preventing bypass of job reconciliation. Preserved queued work may consume a completed historical dependency only when it was explicitly carried forward by the impact transaction and its own key/inputs remain valid. New jobs cannot borrow an invalidated historical scene as if it belonged to their new revision. Historical records are checked against their original bound snapshot. Real Blender scope extraction remains a caller responsibility: scopes_verified=True and manifest digests are not proof without independent validation.

Manifest projection now reports workflow job status/scope/key/attempt/wait reason/lease deadline from the same SQLite read snapshot. Claim tokens and process identity are excluded. The projection continues to say production_validation=not_performed: job checks are not certification of a real stock render. Audit events make state-changing operations visible; heartbeat-only fields may change without a milestone event, so manifest_status compares full projected bytes too.

## Verification and boundary

Pinned CPython 3.12.15/macOS arm64: **135 discovered, 134 passed, 1 Windows junction test skipped**, including 34 new workflow cases and prior 101. Cases cover explicit backed-up migration/reopen/rollback, no implicit install, duplicate-key enqueue, prerequisite/scope mismatch, exact/stale/rejected approvals, lease fencing, concurrent claims from separate connections, cancel/ack/resume, technical and artistic check rules, stale attempts, corrupted-cache rebuild, frame reuse, shared/camera/text/profile changes, preserved historical dependencies, preview/text approval reuse and manifest redaction. Real subprocess termination preserves a claim until a verified-dead probe recovers it; no Blender/render was run.

All fixtures, schema backups, synthetic outputs and local environments used by existing tests remain in ignored runtime/ test folders. No live root database was created, dependency installed, original media touched or remote service contacted by these tests. Windows/Linux execution remains pending. Stage milestones are expressed through job prerequisites/statuses; this phase does not label an entire project prepared because one presentation succeeded. Human UI/authentication, actual validators/executors, application CLI/entry Skill and Phase 1.7 remain unstarted.

## Subsequent Phase 3 contract

The historical tests above remain the Phase 1.6 baseline. [Phase 3](phase-3-templates-scenes.md) adds optional exact-job claiming and a narrowly validated technical-only scene-assembly report; generic scene and later-stage visual requirements remain in force. Visual review is recorded as pending, with no artistic exception or Preview approval fabricated.
