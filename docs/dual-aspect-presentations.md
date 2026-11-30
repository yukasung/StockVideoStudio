# Landscape and portrait presentations in one project

Accepted planning extension, **2026-11-30 (Asia/Bangkok)**: one animation project
supports 16:9 and 9:16, with shared scene/motion and independent cameras, Previews,
approvals and delivery variants. This expands the planned delivery scope beyond
the earlier 16:9-only MVP. It does not implement or enable portrait production.
No dependencies, MCP connection, Blender launch, media generation or real file
inspection is authorized by this documentation task. MCP-only and manual website
upload one file at a time without CSV remain mandatory; 1:1 remains deferred.

## Project structure and output lineage

Keep project → revision → one shot → two Presentations → output variants. A
different aspect is not a new project or new animation. Use separate stable
Presentation and camera IDs for landscape and portrait; labels below are examples,
not new catalog IDs or hardcoded object names.

| Presentation | Aspect | Camera example | Planned full-size video | HD from that video |
| --- | --- | --- | --- | --- |
| Landscape | 16:9 | LandscapeCam | 3840×2160 | 1920×1080 |
| Portrait | 9:16 | PortraitCam | 2160×3840 | 1080×1920 |

These are proposed output profiles to bind in the actual consolidated plan and
test on the target engine/platform, not claims that a platform accepts either.
Frame rate/range, duration, clip/loop policy, geometry, material animation and
seeds are shared by default. Adjust each camera, composition and any explicitly
declared per-presentation settings; never stretch a landscape image to portrait.
Major composition/concept changes still require appropriate reference/plan review.

All `.blend`/Preview/frame/video attempts use unique revision/presentation-aware
paths inside the same project. A shared scene may contain both cameras, but the
worker must bind the exact active camera, dimensions and profile for each job.
Any derived scene saves are new artifacts, not overwrites of the shared source
or Template. Keep all final videos together in exports/, with aspect/resolution
in names; isolate frame inventories and attempt namespaces by Presentation.

HD is generated **only from the accepted validated encoded 4K video of the same
Presentation**. Landscape HD cannot come from portrait 4K, or the reverse. No
separate Blender HD render, frame-cache-to-HD shortcut or cross-aspect conversion
counts as this lineage. Bind source video ID/hash, Presentation ID, conversion
settings/tool identity, decoded properties/comparison and human delivery review.

## Review and sequential queues

1. Confirm the project plan's selected aspects, shared content, two camera
   compositions, profiles and budgets. An existing 16:9 approval does not add 9:16.
2. Build the scene from a Template copy and create real camera-rendered still
   Previews for each selected Presentation. User accepts/rejects each independently
   before the affected animation-construction pass; an accepted landscape still
   does not approve portrait composition.
3. Produce full-motion Preview per Presentation, including encoded seam checks for
   loops. Review each camera's full clip; preserve rejection/unknown results.
4. Show the render selection as exact project/revision/Presentation/profile/hash
   rows, not project IDs alone. Confirm sample timing/storage per Presentation and
   aggregate run limits before release. The user may release landscape now and
   leave portrait waiting, or authorize both in an explicit list.
5. The one local worker renders selected 4K jobs sequentially through the reviewed
   MCP adapter, with existing frame recovery, budget and session-ownership guards.
   Review technical/visual final outputs and derive/review matching HD. Conversion
   still waits for required source-review gates; do not bypass current guards for
   throughput. Shared uncertainty pauses the queue, not another scene dispatch.
6. Review metadata one animation at a time, showing both included aspect videos
   and exact common/override text. Prepare only explicitly selected accepted files
   for the user's manual website upload, with no CSV or automated browser action.

Approval records must bind revision, shot, Presentation, camera/scene/settings
fingerprints, Preview/video/report hashes and the selected review round. Still,
motion, budget, final-video and HD decisions remain distinct; group decisions must
list the exact rows. Partial readiness is reported per Presentation. A project or
batch summary cannot claim all-aspect completion because one landscape job passed.

## Impact and reuse rules

| Change | Required impact evaluation |
| --- | --- |
| Shared geometry, material, lighting, animation, seed, duration or FPS | Recheck all dependent Presentations and downstream frame/video/metadata decisions |
| Only PortraitCam or portrait settings | Recheck portrait still/motion/render/HD and relevant metadata; reuse landscape only with verified unchanged scope evidence |
| Only LandscapeCam or landscape settings | Symmetric landscape impact; portrait independence must be proven |
| Conversion codec/profile only | Recheck affected conversion/output/compatibility; no Blender rerender when source scene/video is unchanged |
| Category, Title or Keywords only | Recheck affected metadata/package mappings; no render or source rename |
| Add 9:16 to an already reviewed 16:9 job | Create a pending Presentation; review its composition/motion/budget and re-evaluate common metadata scope; do not inherit landscape approval |

Hashing a changed monolithic `.blend` alone does not prove a change is camera-only.
Use validated shared/per-presentation dependency fingerprints and explicit scope
equivalence evidence before reusing another aspect's outputs. If independence is
unknown, conservatively invalidate and report the affected gates; never simply
ignore a file change. External manual edits require the same evaluation.

## Metadata and filenames

One project metadata.md overview holds common English Title/Description/Keywords
for content visible across all selected delivery Presentations, plus explicit
aspect-specific overrides and per-file technical rows. Identical-content HD/4K
within an aspect share text. Different portrait framing may remove a subject or
change the concept, so its metadata cannot inherit unsupported landscape claims.
Category changes are human-confirmed; shared `digital`, `abstract background`,
`particle`, `neon`, `3D` and `vj loop` proposal rules remain evidence-dependent.

After the user's exact per-animation/aspect text approval, create safe new
Title-based delivery copies with stable ID/revision/aspect/resolution suffixes,
for example `<title>-<id>-r003-16x9-4k.mp4` and `-16x9-hd.mp4`, with portrait
siblings `-9x16-4k.mp4` and `-9x16-hd.mp4`. Preserve original render/internal scene
names and old packages; prevent collisions. Map copy-ready text to the exact
selected file hashes, not filenames alone. No CSV is generated.

## Older sources and cropped video

An imported legacy `.blend` can propose a second camera on a new working copy
after authorized MCP inspection and plan review; originals remain untouched.
For finished videos, preserve the [existing-render intake](existing-render-intake.md)
route and do not open Blender/rerender automatically. A proposed crop/reframe is
a separately authorized derived-video operation with its own Preview/review and
lineage, not a camera render or native portrait-4K proof. Cropping 3840×2160 to
9:16 cannot supply native 2160×3840 detail; do not upscale and label it native 4K.
If suitable portrait 4K does not exist, report that deliverable missing rather
than silently substituting a landscape-derived file for the same-aspect rule.

## Implementation backlog and planned acceptance

The pure Presentation model recognizes these ratios, but configuration, scene,
Preview and delivery services still enforce the initial 16:9 production scope.
No defaults or guards are changed here. Implement/review an explicit aspect-
capability matrix after the MCP adapter contracts; extend profiles, camera-bound
Preview/gates, render/frame inventories, same-aspect conversion, impact/recovery
and metadata packaging together. Never enable 9:16 by only loosening one validator.
Single-shot/one-worker and existing no-bake scope remain; multi-shot/1:1 are not
added. Start with offline tests, then separately authorized real dual-aspect
Template and batch acceptance on the chosen host. No new dependencies/CLI/schema
or production support is provided by this plan.

| ID | Planned acceptance case (not executed) |
| --- | --- |
| A01 | One project/revision/shot has two distinct camera/Presentation bindings; existing 16:9 data remains valid and unsupported aspects fail honestly |
| A02 | Still and motion approvals bind each aspect independently; a rejected/waiting portrait does not acquire landscape decisions |
| A03 | Render selection lists exact aspect/revision rows; one worker executes only approved rows within per-aspect and total budgets |
| A04 | Active-camera/dimensions mismatch blocks output; frame/cache/attempt paths never collide across aspects |
| A05 | Shared edits invalidate both; camera-only reuse requires actual dependency equivalence, otherwise invalidates conservatively |
| A06 | Landscape HD consumes only landscape 4K, portrait HD only portrait 4K; wrong source/aspect/hash or missing source review blocks conversion |
| A07 | Decode/timing/colors/loop checks and human final delivery review pass separately for every included aspect/variant |
| A08 | Common metadata covers actual shared visible content; aspect overrides and exact text/order remain human-reviewed per animation before file preparation |
| A09 | Interrupted/cancelled/unknown render reconciles the correct camera/aspect/frame map without duplicate work or cross-aspect reuse; partial completion is explicit |
| A10 | Legacy/imported sources preserved; crop/upscale never becomes false native portrait-4K proof; backup/restore retains both aspect bindings without auto-resume |
| A11 | Title-based copies have safe aspect/resolution-aware names and exact metadata mappings; no CSV or upload/submission execution |

A01–A11 are requirements, not completed tests or actual Blender capability claims.
