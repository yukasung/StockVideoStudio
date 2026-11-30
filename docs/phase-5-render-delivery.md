# Phase 5 render, recovery and HD delivery

Authorized 2026-11-29 (Asia/Bangkok). This implements system services and synthetic protocol tests while actual Phase 3 Blender work remains postponed. No installation, real production run, Phase 6 or automatic upload is authorized by this implementation. See [readiness](phase-5-readiness.md).

## Preconditions and supported scope

Schema 3 and the existing Workflow/Workspace services remain authoritative; no migration is needed. A successful Phase 4 job with a current, explicit human review is mandatory. Production additionally requires the structured Phase 3 scene adapter, verified registered dependencies, matching Blender executable/worker/math hashes, matching Preview build/color/timing and a production Preview validation record. Unknown raw .blend jobs cannot enter production rendering. Scenes are copied into new attempt bundles before opening with auto-execution disabled; masters and registered scenes are never edited.

MVP is one machine, one claimed worker, Eevee, opaque sRGB PNG8 source, one 16:9 presentation, no simulation/drivers, no motion blur/warmup. Native production is 3840×2160 plus a 1920×1080 downscale, H.264/yuv420p/MP4, fixed rational FPS and exactly frames 1..N (3–1800 frames, at most 60 seconds). N+1 is never delivered. Each Blender frame process has an explicit 1–60-second deadline. Clips outside these limits need a separately reviewed extension.

`DeliveryProfiles.create` publishes a new immutable `runtime/intake/delivery-profiles/<id>/<version>/profile.json`. Parameters include native/HD dimensions, CRF, preset, source transfer, output primaries/transfer/matrix/range and per-frame deadline. Fixture profiles allow smaller sizes only with explicitly injected Python fixture adapters. CLI has no fixture switch. Profiles specify encoding settings; they are not visual approval or proof of installed encoder/filter support.

`profile-select` creates a new hierarchy revision with both Output profile hashes, preserving shared Scene/shot/presentation inputs. Existing Preview review remains valid for output-only changes; relevant budget decisions become stale. Existing history is retained. Selecting a conflicting additional output strategy is rejected.

## Sample and resource authorization

`sample-request` freezes Preview, Scene bundle, profile and backend identities. `run` renders frames 1, middle and N at native size, validates their PNG data and registers sample evidence. Estimate uses the slowest measured sample × N × 1.5 + 60 seconds, and maximum measured PNG bytes × N × 8 + twice dependency bytes + 16 MiB. These are conservative planning heuristics, not a capacity guarantee. Memory is explicitly unmeasured. The current per-attempt runtime/storage guards and free-space check still apply; actual tool speed/storage require real benchmarks.

Only a bound `delivery-sample-technical` report can complete this sample contract with visual review unresolved. This is technical estimation, not content approval. Generic sample jobs do not gain an exemption. The estimate and registered sample files are checked on reuse.

`request` specifies positive seconds and byte limits. `authorization` returns the estimate, limits, current Preview/budget gate bindings and alternatives. Human `authorize` confirms that exact packet and records both gates; an estimate above either limit blocks authorization. Alternatives require explicitly changing scope/profile/quality and re-benchmarking, or choosing a larger budget. No silent quality reduction. Limits are per attempt, including conversion attempts; they are not a cumulative historical storage quota or an OS-level quota. Retained previous attempts continue to consume disk.

## Recovery, publication and conversion

Each attempt gets a new path under `runtime/jobs/`; registered frame/report history lives under the same project. Reuse requires matching job input key, valid registered hashes, PNG dimensions and opaque pixels. Missing/corrupt frames are generated under new names. Known intents written before DB finalization and registered frames missing an inventory row are reconciled after verification. Arbitrary unknown files are not adopted. Partial/corrupt attempts remain intact. The persisted process identity is the actual attempt directory containing child PID/process logs. Lease expiration alone never proves process death; use the existing explicit recovery probe and resume services. Cancellation checks/heartbeats propagate to child adapters, which terminate/wait before the job stops. A failed encode restarts encoding from the ordered verified sequence without rerendering valid frames.

Native encoding performs an explicit sRGB transfer to limited-range BT.709 transform before tagging. HD conversion uses a Lanczos downscale of the approved native output with explicit BT.709 limited-range input/output interpretation. Conversion never overwrites or upscales the native original; its binding is verified before/after conversion and during later packet review. Native and HD exports use descriptive resolution/revision/unique-attempt names in the same project's `exports/`, independent of metadata Title.

FFprobe checks the single video stream, codec/pixel format, dimensions, SAR, progressive scan, rational FPS, all frame timestamps/count/duration and color tags/range. FFmpeg fully decodes the output with errors treated as failures. Tags alone never prove pixel accuracy or visual quality. Filters/options were reviewed against [official FFmpeg colorspace/scale documentation](https://ffmpeg.org/ffmpeg-filters.html#colorspace); actual encoder/filter availability and color-chart/gradient comparison remain pending on real tools. Existing-tool processes are bounded to 60 seconds per media subprocess and retain logs/PIDs. No download or install fallback exists.

Native and HD jobs pause at `waiting_input` after technical validation. Human review of the exact packet requires whole-clip/source fidelity, colors/gradients and absence of artifacts; HD additionally requires comparison with native. Loops require at least three encoded repeats and seam inspection. Latest rejection, changed output/source/report or changed relevant scope invalidates approval. `Workflow.finish` and cached dependency checks both require the bound Phase 5 human record; generic `visual=pass` cannot bypass it. Conversion is requested only after native review succeeds. Actual memory/performance, no frame loss, visual seamlessness and color fidelity are not certified by synthetic tests.

## Operator CLI

All commands use the selected existing interpreter: `python -B scripts/studio.py`. Global `--workspace` / `--database` precede commands. Machine-local executable paths come from existing configuration. Example sequence uses actual IDs/relative JSON files supplied by the operator:

```text
render readiness
render profile-create --file <profile-json>
render profile-select <project> --presentation <presentation> --profile <saved-profile>
render sample-request <approved-preview-job> --profile <saved-profile>
render run <sample-job>
render request <sample-job> --seconds <integer> --bytes <integer>
render authorization <render-job>
render authorize <render-job> --file <authorization-json>
render run <render-job>
render inventory <render-job>
render inspect <render-job>
render review <render-job> --file <review-json>
render convert-request <approved-render-job>
render run <convert-job>
render inspect <convert-job>
render review <convert-job> --file <review-json>
```

Authorization JSON: `actor`, `reason`, `binding` from current authorization packet. Review JSON: `actor`, `reason`, `binding` from inspect, `decision` (`approved`/`rejected`), `checklist`. Checklist booleans: `whole_clip`, `source_fidelity`, `color_and_gradients`, `no_artifacts`, `hd_comparison`; integer `repeat_cycles`. Never invent these findings for actual media. `render complete <job>` recovers completion after a genuine recorded approval. `jobs cancel` / `jobs resume` retain their existing explicit contracts. Readiness never initializes a DB or asserts actual acceptance. No metadata, upload or submission commands are added.

## Planned existing-video delivery extension

The [existing-render intake plan](existing-render-intake.md) proposes receiving validated user-rendered 4K and deriving HD without running Blender. Current native/HD jobs depend on existing Scene/Workflow evidence and human review; they have not been changed to import arbitrary videos. Design a separate evidence-bound import review contract rather than creating fake render jobs or marking old Preview/budget gates approved. Retain source-video human review before conversion, encoded-4K-only lineage and final HD comparison. No importer, conversion execution or new CLI is supplied by this planning update.

## Planned same-project dual-aspect delivery extension

The [dual-aspect plan](dual-aspect-presentations.md) adds proposed landscape 3840×2160→1920×1080 and portrait 2160×3840→1080×1920 delivery profiles. Each HD is converted only from its own accepted encoded 4K video. Final render authorization, native/full-size proof, frame recovery and final reviews are per Presentation with aggregate run budgets. Historical subprocess/PID behavior above is not an MCP capability claim, and current 16:9 guards remain unchanged. No portrait support, crop/upscale substitute, dependency installation or actual render is enabled by this planning update.

## Latest profile amendment: direct portrait FHD

The [revised two-file plan](dual-aspect-presentations.md) uses landscape 4K→HD and direct portrait 1080×1920/100%, not portrait 4K→HD. Future services must distinguish direct rendered targets from converted derivatives, bind the exact saved `.blend` camera/profile/hash, and preserve independent approval/frame recovery. No fake converted state/source-4K record and no blanket bypass of human delivery review. Current implementation and historical 16:9/process contracts above are unchanged; this is not an enabled profile or authorized Blender operation.
