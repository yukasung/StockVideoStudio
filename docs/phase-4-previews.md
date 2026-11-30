# Phase 4 — Preview packages, measurements and human review

Authorized 2026-11-29 (Asia/Bangkok) as system/fixture work before actual Blender work. The user postponed real Phase 3 operations. Scene/reference/tool prerequisites remain enforced: this implementation does not fabricate a Scene, render real previews, install dependencies or start Phase 5. Actual Phase 4 acceptance still requires the three real reviewed previews described in [plan](plan.md).

## Scope and readiness

The stock-video-studio entry routes stock-video-renderer handoffs and stock-video-validator review. Python owns media/hash/state checks; Skills propose and interpret. Schema 3 remains unchanged; existing job/artifact/check/result tables store immutable packages/reviews. Existing-media validation can run with an already installed FFprobe/FFmpeg; actual Preview generation from Blender is a producer handoff while Phase 3 is deferred.

```text
python -B scripts/studio.py preview readiness
```

Use existing Python 3.12.15. Readiness only discovers tools/database; it neither initializes a DB nor certifies media. Missing Scene, human-confirmed Reference, profile or tools blocks the corresponding operation. Public CLI has no fixture decoder/success switch. Injected synthetic inspectors exist only in tests.

## Versioned calibration profiles

No universal loop threshold is shipped as production-ready. Proposed profiles contain schema_version=1, id, version (v001 etc.), metric=rgba-grid-mae-v001, scope (fixtures/production), conditions and thresholds.

Conditions require blender_build, engine=eevee, view_transform, look, finite exposure, motion_blur (boolean), warmup_frames (nonnegative integer), width=320, height=180, fps_num (1–32767) and fps_den (1–1001), effective 1–120, codec=h264 and pix_fmt=yuv420p. They describe the declared producer/calibration context; they are not proof Blender used those settings. One profile applies only to matching conditions. The initial metric/video size is deliberately bounded at 320×180; a separate native-resolution still is required. HD metric adapters/perceptual algorithms are not implemented by this contract.

Thresholds require finite endpoint_mae, wrap_ratio, duplicate_epsilon, motion_floor, brightness_step and direction_cosine. Normalized error/brightness/floor values are 0..1, wrap_ratio >=1 and direction_cosine is -1..1. Choose values from actual matched evidence, never copy fixture cutoffs as stock-quality standards.

Calibration cases require kind, frames (ordered delivered PNG paths), endpoint (separate diagnostic PNG), conditions and evidence. At least good, endpoint-jump, duplicate-pause and flicker cases must be supplied. Good must pass without flags and each labelled negative must trigger its expected check. Case labels/provenance remain human-supplied evidence. The service copies selected evidence into a unique runtime/intake/preview-calibration/<id>/ snapshot, computes metrics and retains failed proposals.

```text
python -B scripts/studio.py preview profile propose --file <profile-json> --cases <case-list-json>
python -B scripts/studio.py preview profile binding <proposal-json>
python -B scripts/studio.py preview profile approve <proposal-json> --actor <human> --reason <reason> --binding <shown-hash>
```

Approval rechecks frozen evidence/metrics and creates one absent runtime/intake/preview-profile-versions/<id>/<version>/approved.json. An occupied ID/version cannot be replaced; use a new version. Existing jobs pin the selected profile hash, never latest. Changing original calibration sources does not change frozen evidence; changing the frozen copies invalidates their approval. Fixture-scoped profiles cannot be used by the public production media inspector.

## Measurements and limits

The shared standard-library PNG decoder supports the existing non-interlaced 8-bit RGB/RGBA subset with CRC/size/decompression/filter checks. It can now return decoded RGBA samples without changing the existing reference-inspection result/hash. No image library is installed. Native stills are PNG, rather than the plan's illustrative JPEG filename; JPEG/other still conversion remains outside this implementation.

Each 320×180 metric frame uses a deterministic 32×18 RGBA grid. Raw sample MAE compares frame 1 with diagnostic N+1. Actual delivered wrap N→1 is compared separately with median neighboring deltas. N and 1 are adjacent samples, so they are not required to be equal. A near-duplicate wrap with nonzero neighboring motion flags a possible pause. Signed sample-delta cosine flags possible direction changes; mean sampled RGB changes flag brightness changes. Neighbor/brightness series and measurements are retained in the validation report.

This is neither SSIM nor optical flow, perceptual color management, whole-frame detail inspection or legal/visual originality proof. Grid sampling can miss localized errors; direction/brightness flags can reflect intentional motion or lighting. A metric_pass is not a seamless/visual certificate. Known endpoint/state differences fail technical validation. Potential wrap/pause/direction/brightness issues require an explicit scoped interpretation; all media still needs whole-clip/native-still/human review.

Loop producer state coverage explicitly records transforms, camera, materials, lights, procedural_time and temporal_history as equal/different/unmeasured/not_applicable. Known differences block loop approval; unknown coverage becomes a named human-review gap requiring an explanation, never an automated pass. No claim of Blender state inspection is made from these producer declarations alone. Start-end clips do not require a loop endpoint or seam/repeat evidence.

## Request and producer handoff

```text
python -B scripts/studio.py preview request <project-uuid> --presentation <uuid> --scene-job <uuid> --profile <approved-profile-json> --round v001
```

A request needs a registered successful Scene prerequisite, current presentation/shot and matching approved profile. Initial presentation support is 16:9, with 3–1800 frames and duration at most 60 seconds. Existing guards verify Scene/reference/plan hashes and scope before enqueueing. An absent Scene cannot be bypassed by proceeding to Phase 4. A request creates only a queued job: no dummy PNG/MP4, image provider call, renderer or final-render job is created. Retry of the same request is deterministic; a new Preview round/profile/Scene produces a new bound request and needs its own media/review.

The existing-media manifest requires:

- video and still: workspace-relative actual MP4 and native PNG paths.
- endpoint: separate diagnostic N+1 PNG path for a loop, or null for start-end.
- scene_sha256: exact requested registered Scene hash.
- conditions: exact approved profile context.
- state_checks: the six explicit coverage statuses above.
- producer and evidence: nonempty provenance/inspection-limit descriptions.

Workspace paths, symlink/escape and immutable-write guards apply. External media must first enter through separately authorized intake; no implicit move/import from other drives is performed here. The producer supplies a finished existing file; packaging snapshots its bytes before validation. Later producer edits do not silently replace the reviewed snapshot.

```text
python -B scripts/studio.py preview publish <job-uuid> --manifest <manifest-json>
```

Only the specified Preview job is claimed, with heartbeat/cancellation and a preserved attempt under runtime/jobs/. Existing configured FFmpeg/FFprobe are used, with fixed argument arrays, no shell, local input protocol restriction, bounded processing and logs/process records. Video input is bounded to 256 MiB. The adapter requires one MP4 H.264/yuv420p progressive square-pixel video stream and no other/audio streams, exact rational FPS, decoded count N and expected duration within 0.1 frame. Individual frame timestamps must be consistent within 0.0001 second. Unsupported/unknown facts block validation instead of receiving visual exceptions.

FFmpeg decodes every frame to new PNGs with overwrite disabled and timestamp passthrough. A successful probe header/process exit alone is insufficient. N+1 must not be encoded into the delivered video. Decoder failure, extra/missing frames or changed bytes retains the attempt without successful publication. These are application bounds, not an OS memory/disk sandbox or hard quota; large attempts require adequate local free space and no automatic cleanup is performed.

Known media/still/frame/diagnostic copies, report and preview.json bundle are registered through expected-hash artifact intents under projects/<month>/<project>/previews/rNNN/<presentation>/<attempt>/. The native still must match the presentation's delivery dimensions. Packet membership/report/profile hashes bind the review, and the job pauses waiting_input. Scalar validation never approves its own visual quality.

## Exact human review and completion

```text
python -B scripts/studio.py preview inspect <job-uuid>
python -B scripts/studio.py preview status <job-uuid>
python -B scripts/studio.py preview review <job-uuid> --file <review-json>
```

Inspect supplies actual media/still/diagnostic/frame/report paths, Concept/Reference/plan context, measurements, limits and current binding. Open the actual video/native still/reference. For a loop inspect at least three normal-speed repeats plus slow seam inspection. Review JSON contains actor, decision (approved/rejected), reason, binding, checklist and exceptions.

Checklist booleans: reference_fidelity, whole_clip, native_still, seam_slow, no_unwanted_text, no_logos_watermarks, no_clipping_zfighting, acceptable_aliasing_banding, motion_quality and lighting_consistency. repeat_cycles is a nonnegative integer; loops require >=3. Start-end does not require seam_slow=true or repeat cycles. Never mark a check performed if it could not be inspected.

Every remaining interpretation/gap flag needs one exception `{ "flag": "<exact flag>", "reason": "<intent or actual manual inspection evidence>" }` for this packet only. If the feature is unacceptable, reject/fix it; do not merely explain away a known factual or unintended quality error. Technical failure cannot be approved or waived. Human actor aliases are trusted local evidence, not authentication.

An immutable review artifact binds the package and current camera/Scene/shot/profile scope. Exact approval allows the service to record visual pass from that human decision and finish the Preview job. Direct validator checks cannot finish a Phase 4 job without the registered approved human packet. A later rejection or changed video/still/profile/Scene/camera blocks downstream reuse, even if the job once succeeded. Metadata-only revisions may preserve the review when pixel/scope inputs are unchanged; old approval does not transfer to a new Preview round.

If a process stops after the human record is saved but before completion:

```text
python -B scripts/studio.py preview complete <job-uuid>
```

This explicitly completes only a still-valid existing approval. It never invents approval or resumes cancelled work. Active/interrupted process recovery remains governed by existing probe/lease/cancel services. Backups include immutable profile evidence, packages and review artifacts without reconstructing decisions from filenames.

## Downstream and stop point

Existing workflow completion/result checks validate the current Phase 4 human record. The future render Preview-gate binding includes that exact record; a new review invalidates an older matching render-gate confirmation. Render budget remains a separate required decision. No sample/final-render executor or final render is started by Preview approval. Pipeline tests use synthetic estimate/render request records only to verify these guards.

Actual Blender Preview generation, real threshold calibration, perceptual/native-video acceptance, the actual Tunnel/Object Reveal/procedural reviewed Previews and final-output checks remain pending. Phase 3 actual acceptance is postponed, not waived. See [Phase 4 readiness/test report](phase-4-readiness.md).

## Optional typed MCP still gate (2026-11-30)

`preview request --require-still-gate` opts a Preview job into
`phase-4-mcp-still-gate-v001`. An injected typed backend captures one new still
from the exact registered Scene into a unique attempt. The service independently
checks dimensions/hash, registers an immutable packet and binds the human
decision to the Scene, image bytes and presentation scope. Full-motion Preview
publication is blocked until that exact still is approved; rejection, stale
binding, changed bytes or changed scope cannot release it. Still approval does
not approve motion, final rendering, metadata or upload.

The current live server lacks the typed tool, so only fixture integration is
accepted. No live still or animation was generated by this amendment.

The process options were checked against official [FFprobe](https://ffmpeg.org/ffprobe.html) and [FFmpeg](https://ffmpeg.org/ffmpeg.html) documentation. Actual installed-build integration still needs execution; this documentation does not certify a toolchain.

## Planned landscape/portrait Preview extension

The [dual-aspect plan](dual-aspect-presentations.md) adds two cameras/Presentations within a single project, independent camera-rendered stills before animation, then per-aspect full-motion Preview and exact human decisions. The 16:9 request limits documented above remain current implementation, not portrait acceptance. Extend capability/profile checks and preserve per-Presentation hash/approval bindings in a future authorized implementation; no actual Preview or code change occurs here.

## Separate render-ready file amendment

Under the [latest plan](dual-aspect-presentations.md), landscape 4K and portrait FHD use two separately saved `.blend` files inside the same project/reviewed source revision. Each still/motion Preview and decision binds the exact file/camera/profile/hash; portrait profile is 1080×1920/100%, not a 4K proxy or inherited landscape setting. Any changed saved snapshot needs impact evaluation before reuse. This adds planning requirements only, not runtime profile support.
