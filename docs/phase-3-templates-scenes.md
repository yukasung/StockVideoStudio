# Phase 3 — Template and Scene services

Implementation authorized 2026-11-29 (Asia/Bangkok), without new dependencies or Phase 4. The user confirmed that Blender and Tunnel source assets are not available. **Actual Phase 3 acceptance is blocked**: no actual verified Reference, inspected Tunnel master, installed Blender or real test render exists. Unit/protocol tests are not Blender compatibility certificates. See [readiness and test report](phase-3-readiness.md).

## Operation boundaries

All operations enter through stock-video-studio, assisted by blender-director for proposals/evidence. Python services own containment, hashes, exclusive writes, approvals, job claims and process execution. The built-in Blender worker is explicitly executed with --factory-startup, --disable-autoexec and --python-exit-code 70; opening a file uses use_scripts=False. Imported Text blocks are never executed, arbitrary user Python/eval is not supported, and drivers/simulation/unsupported time-dependent modifiers are rejected before construction/render tests. This is not an OS-level sandbox against malicious files or concurrent local programs.

No new SQLite migration is needed. Schema-3 intake_files/intake_events store immutable plans and decisions; existing projects, artifact intents, registered hashes and workflow gates remain authoritative. Template manifests are concrete immutable execution contracts under templates/blender/<id>/<version>/; they do not approve other catalog/library definitions or Keyword Masters. Existing generic library compatibility contracts remain unchanged.

Read-only readiness requires no initialized database:

```text
python -B scripts/studio.py blender readiness
python -B scripts/studio.py blender readiness --request <request-uuid>
python -B scripts/studio.py blender probe --executable <existing-Blender-command-or-path>
```

Use the existing pinned Python 3.12.15. Explicit --executable or configured executables.blender resolves the existing tool; no download/install occurs. Probe runs the trusted worker and records executable/script hashes, Blender version/build, bundled Python, actual accepted Eevee engine identifier and default color transform/look. Presence/probe alone does not prove GPU, file compatibility or render readiness. The parser admits Blender versions >=4.2 and <6, with runtime enum assignment; this is an implementation allowance, not certification of that entire range. Exact builds require their own real smoke evidence. Missing capabilities leave the stage blocked.

## Source intake, dependency evidence and immutable versions

The user supplies a folder and explicit selected-file inventory; the service does not search arbitrary drives or collect an entire external asset tree automatically. Example inventory contract:

```json
{
  "schema_version": 1,
  "entrypoint": "Tunnel.blend",
  "rights_status": "unresolved",
  "rights_evidence": "Describe source/license evidence and unresolved points",
  "files": [
    {"path": "Tunnel.blend", "sha256": "<actual SHA-256>", "rights_evidence": "Author/license evidence"},
    {"path": "textures/surface.png", "sha256": "<actual SHA-256>", "rights_evidence": "Texture license evidence"}
  ]
}
```

This is a contract illustration, not real evidence. Each file may additionally declare ai_use as unknown/not-ai-generated/ai-generated; omission is stored explicitly as unknown. This is separate from rights and future platform disclosure. Include all linked .blend libraries/textures/fonts and other supported dependencies. Paths must be portable relative paths with no traversal, links/junctions, case/Unicode collisions or special files. Known credential and executable/script files are not source assets. External originals require explicit read scope:

```text
python -B scripts/studio.py template import --source-root <path> --inventory <workspace-relative-json> --allow-external-source
```

Omit --allow-external-source for a contained workspace source. Source bytes are read without edits, checked before/after copying, and retained in assets/intake/tunnel-source-<uuid>/source/ with original relative filenames/layout. Failed attempts stay in place. Intake does not claim that the .blend decoded successfully or rights are resolved. No source is moved/renamed and no scene/master is overwritten.

First run passive inventory to discover object/camera names and unsupported features without needing a finished control definition. It does not render or certify a master. Then inspect using a previously probed tool and explicit template definition:

```text
python -B scripts/studio.py template inventory <intake-json> --capability <capability-json> --executable <existing-Blender>
python -B scripts/studio.py template inspect <intake-json> --definition <definition-json> --capability <capability-json> --executable <existing-Blender>
python -B scripts/studio.py template binding <review-json> --executable <existing-Blender>
python -B scripts/studio.py template promote <review-json> --actor <human-alias> --reason <reason> --binding <shown-hash> --executable <existing-Blender>
```

Definition schema 1 includes id, version (v001 etc.), settings, motion, parameters and loop_strategy. Settings/motion use the contracts below. parameters maps each declared object name to numeric [minimum,maximum] bounds for base/amplitude/cycles, including the declared default. Every control must exist; source camera is required. Existing animation is supported only on declared control objects, whose animation data is explicitly replaced on a disposable copy. Undeclared animation, drivers, cache/simulation/time-node capabilities, compositor file-output nodes and dependencies absent from the licensed inventory fail closed.

The inspector opens the copied source, inventories dependencies with Blender, builds a disposable test scene, copies it and dependencies to another directory and reopens/renders two 320×180 PNG diagnostic frames. Absolute/out-of-root and missing dependencies are rejected; they are not silently packed or downloaded. Blender may access file references while loading; disabling scripts is not an OS filesystem sandbox. Inspect only trusted, explicitly supplied source bundles. Unsupported absolute references or dependencies require a separately reviewed source-copy adaptation, never edits to the original.

Inspection freezes source/config/script/tool/report/image hashes. Promotion requires confirmed rights and a human decision for the exact binding after reviewing the actual evidence. Only an absent templates/blender/<id>/<version> directory can be reserved. A narrow publishing path can create new master members there; normal Workspace production writes still reject the entire master tree. Partial versions are preserved and cannot be reused. Manifest is written last; production load validates member hashes. Master source entry filenames are preserved under source/<entrypoint>, rather than renaming the original to master.blend.

A master is pinned to its exact inspected tool/script/build contract. Changed scripts, binary/build, missing/modified masters or different parameter bounds require new review/version evidence; no automatic cross-machine certification. The library approval is technical/rights evidence, not platform eligibility or a claim about AI disclosure. Source AI use/platform status remains unresolved unless separately documented; no inference is made from a filename or reference.

## Consolidated scene plan

A new plan requires the current actual verified Concept/Reference and a current tool probe. Supported adapters are template, object-reveal and procedural-orbit. A missing template never triggers a procedural fallback. Template route must match the confirmed concept route and selected master; the two newly constructed probe routes require a procedural concept and carry a null template identity.

```text
python -B scripts/studio.py scene-plan propose <request-uuid> --file <plan-input-json> --executable <existing-Blender>
python -B scripts/studio.py scene-plan binding <plan-json> --executable <existing-Blender>
python -B scripts/studio.py scene-plan approve <plan-json> --actor <human-alias> --reason <reason> --binding <shown-hash> --executable <existing-Blender>
python -B scripts/studio.py scene-plan allocate <plan-json> --approval <approval-json> --slug <project-slug> --executable <existing-Blender>
```

Plan input fields: schema_version=1, adapter, capability (relative probe receipt path), template_manifest (relative manifest path or null), settings, motion, budget, quality_checks and route_rationale. The stored immutable plan additionally freezes Concept/Reference bindings, master/capability/tool hashes, seed, source-project/revision/collection lineage and explicit visual-review limits. Variant plans preserve a known source revision and collection rather than following later source changes. Unknown/no registered source project retains concept lineage without fabricating a source project ID.

Settings fields: frames (2–1800), fps_num (1–32767), fps_den (1–1001), clip_kind (loop/start-end), width=3840, height=2160, engine_id, view_transform, look and exposure (-10..10, up to six decimal places). Effective FPS is 1–120 and duration <=60 seconds. Engine/color fields match the actual probe. FPS and duration are recorded rationally; 300 frames at 30/1 means exactly 10 seconds. These are scene settings, not a claim that a 4K final image/video was rendered.

Motion is a list of 1–32 control objects, one per object. Each entry has object, kind (rotation/oscillation/reveal), axis (0–2), base, amplitude and cycles (integer 1–20). Numeric magnitudes are bounded to ±1000; template overrides must stay inside approved per-control bounds. Arbitrary RNA paths, drivers, expressions and job-specific scripts are not accepted. Rotation changes one Euler component; oscillation/reveal changes one location component. Only declared objects have existing animation cleared. Other transforms/source elements remain as supplied, subject to compatibility checks.

Loop state uses phase=((f-1) mod N)/N. Rotations use continuous unwrapped angles for interpolation with integer harmonics; oscillations are analytic sinusoids. The worker keys guard frames around the interval with linear interpolation. Deliverable frame range stays 1..N; diagnostic N+1 is not appended. Reveal uses a bounded smooth start-end transition and cannot be labeled a loop. The Object Reveal probe uses SVS_Subject/reveal/Z; procedural orbit uses SVS_Pivot/rotation/Z. Their simple generated geometry is an expansion probe, not an approved visual style or substitute for the existing Tunnel source.

budget requires seconds (1–60 total scene assembly seconds) and bytes (16 MiB–10 GiB). Initial free-space/copy estimates and post-attempt size are checked. This is an application check, not an OS disk quota or guarantee against transient overshoot; partial attempts are preserved. Each child is bounded and the job callback enforces the total time budget. quality_checks includes dependencies, periodic-state, reference-fidelity and preview-human-review; later visual checks remain pending. No final-render budget approval is implied.

Combined plan approval is an explicit human confirmation of the current Reference and the whole production plan, as permitted by the interview. It stores foundation reference/plan confirmations and an immutable receipt. Allocation rechecks exact inputs before registering the Project/Revision/Shot/Presentation and planned 4K/HD Outputs. It adopts that recorded combined decision into the existing workflow gates for the exact scene job; it does not fabricate an approval from code-implementation authorization. Interrupted initial allocation can be retried with the same exact plan/approval to recover the known project/job, without changing IDs or reapproving a later rejection. Different approvals, slugs or revisions are not adopted; existing revision workflows need separate review. No image/master copy occurs merely because an unapproved plan exists. Actor aliases remain trusted-local evidence, not authentication.

## Scene assembly and recovery

```text
python -B scripts/studio.py scene build <scene-job-uuid> --executable <existing-Blender>
```

Execution claims only that scene job through the existing single-worker service. Template and licensed dependencies are copied into a unique project staging attempt before editing. A trusted worker opens that copy, configures the scene and saves a new scene path. A relocated copy is reopened with relative dependencies and diagnostic frames rendered. Host validates reports, hashes, settings, PNGs and declared endpoint transforms, then copies known outputs through artifact intents into a unique scenes/<attempt>/ bundle with dependencies beside the scene. It publishes the normal project manifest; nothing is saved to a master or original source.

The runner uses argument arrays, explicit exception exit code, unique request/log/process records and bounded polling. Cancellation stops/waits for the child before acknowledgement; timeouts/errors retain attempts and mark failure. Lease heartbeat and process-identity records support existing explicit process-probe recovery. Resume remains explicit, and a retry uses a new attempt rather than overwriting/adopting unknown partial output. Windows process-tree behavior remains untested; no automatic dead-process inference or distributed execution is introduced.

The **phase-3-technical-v001 assembly contract** allows only a correctly bound scene-assembly validation report to finish technical construction with visual=review_required. Generic scene jobs and all later stages retain their existing visual requirements. This avoids claiming that technical construction approved appearance. A completed scene is eligible for later Preview generation, while reference-fidelity, full temporal/loop checks, Preview approval, render sampling/budget and final rendering remain separately gated and outside this request. Two small diagnostic PNGs are Phase 3 smoke tests, not Phase 4 still/video Preview delivery or human Preview approval.

Existing backups include master/source bundles, project dependencies, plans and process/validation evidence under their existing roots. No backups, outputs, .blend files or production assets are staged into Git by this phase. LFS remains unconfigured.

API/CLI details were checked against official [Blender command-line arguments](https://docs.blender.org/manual/en/5.0/advanced/command_line/arguments.html), [window-manager operators](https://docs.blender.org/api/latest/bpy.ops.wm.html) and [external dependency inventory](https://docs.blender.org/api/5.2/bpy.utils.html). Documentation review does not replace running the selected actual build.

Additional API references reviewed for the built-in worker: [action channel bags](https://docs.blender.org/api/5.1/bpy.types.ActionKeyframeStrip.html) and [Compositor File Output nodes](https://docs.blender.org/api/5.1/bpy.types.CompositorNodeOutputFile.html). File-output nodes are reported by passive inventory and blocked before any render.

## MCP Step 4 amendment (2026-11-30)

The Scene service now accepts an injected typed `BlenderBackend` through
`McpSceneRunner` while retaining all plan/reference/claim/budget/copy/artifact
guards above. The typed contract supports inspect, unique construct/save and
two bounded technical stills; it rejects occupied/escaping paths and verifies
returned hashes. Started/unknown transport failures remain running for explicit
reconciliation. This does not activate the historical subprocess route.

The connected MCP for Blender server does not implement the typed contract and
its broad execute-code capability is excluded. Consequently this amendment is
fixture acceptance only: no actual Scene was opened, changed or saved, and the
original Phase 3 production blockers remain.
