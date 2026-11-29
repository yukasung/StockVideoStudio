# Phase 7 — bounded batches, expansion and recovery

System implementation authorized through Phase 8 on 2026-11-29. Actual Phase 6 MVP and additional Blender/template acceptance remain pending. No binary masters, providers or legacy assets are invented, installed or migrated.

`Batches` stores immutable definitions/events through the existing schema-3 intake file registry. Batch size is 1–20. Duplicate normalized visual descriptors or summaries are rejected before reservations. `step` creates/resumes a separate request per member and calls the original Intake concept/reservation service, retaining history and similarity review. Created concepts wait for human concept/reference decisions; a provider's absence never becomes a generated reference. A blocked member is isolated; retry is explicit. Before/after-proposal interruptions can reuse the already-created request/concept instead of duplicating it.

Cancellation excludes a member from scheduling and requests cancellation of its queued/running project jobs through Workflow; actual running child stop is acknowledged by the original executor. Resuming the batch member alone does not silently resume cancelled production jobs. The operator must separately resume the required job with current input/gate checks. Eligibility is derived from the member's real project/request links, queued jobs and existing _ready checks. `run-one` dispatches one eligible job to the original scene/sample/render/convert/metadata service; only that service claims the exact job and the database single-worker index remains authoritative. No specialist independently claims work, no approval is manufactured, and no batch-wide gate waiver exists. Missing tools/unsupported routes stop with preserved evidence. Review/reference stages continue through their own explicit routes.

The expansion registry covers all ten planned motion types: tunnel-loop, wave-loop, particle-flow, floating-objects, radial-rotation, morphing, pattern-loop, smoke-and-energy, audio-waveform and transition-effects. `propose` records a separate immutable version, clip policy, techniques, cache requirement and rights/compatibility/acceptance evidence. Nothing is enabled from a name/configuration alone. Transitions cannot inherit a seamless-loop label. Simulation/bake-required definitions remain blocked until an actual bake executor is separately implemented and accepted.

`approve` additionally needs the actual typed Scene job and its genuine production Preview review, matching project motion/clip policy, the exact tested master manifest, complete per-version evidence and an explicit proposal hash decision. Readiness rechecks proof files/current Preview approval before reporting enabled. An existing master is never modified. A new style can reuse compatible components; a distinct algorithm still requires actual implementation and acceptance. In this checkout all real versions remain pending because Blender/source assets/reference/Preview are deferred.

API/ComfyUI providers remain unconfigured, as no provider endpoint/cost scope was requested. There is no paid or unattended fallback. Existing Phase 2 capability/handoff contracts remain active. Optional legacy migration remains separately authorized with a concrete inventory; this implementation performs none.

Use the existing full BackupService snapshot/isolated restore path, with writers quiesced, for recovery drills. It includes metadata, batch records, profiles, project artifacts and upload uncertainty. Recovered data does not trigger automatic processing or resend. Tests include a fixture restore of approved metadata and an unknown remote upload, in addition to the foundation integrity/hash/history drills. This does not certify offsite backup, all operating systems or a real media recovery drill.

```text
batch create --file <concept-array-json> --label <label>
batch status <batch-id>
batch step <batch-id>
batch cancel <batch-id> --index <zero-based-index> --actor <alias> --reason <text>
batch resume <batch-id> --index <index> --actor <alias>
batch retry <batch-id> --index <index> --actor <alias>
batch next <batch-id>
batch run-one <batch-id>
expansion readiness
expansion propose --file <definition-json>
expansion approve <proposal> --scene-job <scene> --preview-job <preview> --actor <alias> --reason <text> --binding <proposal-sha256>
```

`expansion readiness` works without creating a database. Actual acceptance needs an existing repository. No empty template folders or dummy production assets are created to match the planned list.

## Planned Template-batch and unattended extension

The accepted [Template-batch contract](batch-template-production.md) adds frozen image-folder intake, per-member Template bindings, still approval before animation, pass-limited construction and a separately approved continuous render queue. The current `run-one` interface is a one-job dispatcher, not an unattended runner. A persistent local loop, human checkpoint presentation, run authorization/budget limits and MCP reconciliation require implementation and B01–B10 acceptance. No new command, schema, automatic resume or real execution is supplied by this documentation change.
