# Landscape 4K and portrait Full HD in one project

Accepted planning revision, **2026-11-30 (Asia/Bangkok)**. One animation project
now has two separately saved render-ready Blender files derived from the same
reviewed source revision: landscape 4K and portrait Full HD. This **supersedes
portrait 4K→HD and the blanket prohibition on HD rendering** in earlier plans.
Landscape HD still comes exclusively from its accepted encoded landscape 4K.
This is documentation only: no configuration, runtime guard or capability is
changed, no dependencies/MCP connection/Blender launch or actual render occurs.
MCP-only and manual website upload one file at a time without CSV remain.

## Files, profiles and provenance

Keep project → shared revision → one shot → two Presentations → outputs. Do not
split one animation into unrelated projects. Preserve the Template/master and
reviewed shared source. Example absent filenames for a render-ready snapshot:

| Presentation | Separate Blender file | Saved camera/settings | Delivered videos |
| --- | --- | --- | --- |
| Landscape 16:9 | scene-r003-16x9-4k.blend | LandscapeCam, X=3840, Y=2160, Percentage=100% | Render 3840×2160; convert that accepted video to 1920×1080 |
| Portrait 9:16 | scene-r003-9x16-fhd.blend | PortraitCam, X=1080, Y=1920, Percentage=100% | Render 1080×1920 directly; no portrait 4K or downscale job required |

Camera/file names are examples, not names to overwrite. Save both as new unique
artifacts within the same project revision/attempt hierarchy; never resave the
Template, shared source or previous reviewed files. Record source revision/hash,
Template/component/animation versions and each derived file's own hash, camera,
Presentation, profile, measured dimensions, frame range and settings fingerprint.
A later attempt/revision uses new absent paths, not the same r003 names again.

Default shared content is geometry/material/light/motion/seed, duration, rational
FPS and loop policy. Compose each camera separately without image stretching.
Any intentional content difference is declared in the plan/reference review.
A source revision is shared provenance, not a filesystem link that automatically
propagates edits: changing one saved file never silently updates its sibling.
A manually edited ready file makes the relevant saved snapshot/reviews stale;
reconcile whether the change was shared animation or aspect-specific and create
new versioned artifacts as needed.

## Saved-file and queue contract

1. Confirm source/Template/reference plan, selected Presentations and exact
   profiles. Save the landscape and portrait render-ready files separately
   through the reviewed MCP adapter on copies, with explicit absent destinations.
2. Render actual camera still Previews for each Presentation. User reviews each
   composition before affected animation work. Produce/review full-motion
   Previews per file/Presentation and inspect actual loop seams when relevant.
3. Bind still/motion decisions to exact file/revision/Presentation/camera/settings
   and evidence hashes. Passing landscape never approves portrait. Saving changed
   content after review requires impact checks and renewed affected decisions.
4. List selected render jobs as exact file/hash/Presentation/profile rows, with
   sample time/storage estimates per profile and aggregate run limits. The user
   may release one aspect or both; no 4K portrait job is silently added.
5. The one local worker opens the exact authorized file via MCP, verifies session,
   scene/file identity, active camera and **effective saved resolution/percentage**
   against the approved job before rendering. Do not change output dimensions
   silently at dispatch. Missing/incorrect settings block that job for review.
6. Render/recover aspect-isolated frame inventories to new attempts. Encode and
   fully decode the landscape 4K and direct portrait FHD, then require their own
   human final-delivery reviews. A direct portrait FHD is a native target output,
   not a converted derivative and not a fabricated converted job/state.
7. After accepted landscape 4K, convert to landscape HD with source hash/profile
   lineage and technical/human comparison. Portrait has no conversion prerequisite
   when the approved direct-FHD profile is selected. Unknown native provenance on
   imported files still remains unknown.
8. Review Category/Title/Description/Keywords one animation at a time, including
   both selected aspect videos and any text overrides, then prepare new delivery
   copies/metadata.md for manual website entry without CSV.

A 1080×1920 frame has one quarter the pixels of 2160×3840; do not promise a fixed
speedup. Estimate actual time/storage on the selected file/profile and reconfirm
budget changes. Shared session uncertainty/cancellation requires reconciliation
before opening another file; the second ready file is not permission to bypass
single-worker ownership or start a second Blender instance.

## Output types and names

Use explicit lineage: landscape 4K is a rendered target, landscape HD is a
converted derivative of that video, portrait FHD is a directly rendered target.
Do not represent portrait as an HD derivative with a fake/missing 4K source. This
is a proposed logical distinction, not a new implemented schema/enum or CLI flag.
A future implementation must adapt validators, finish/cache dependencies and
project completion checks together; it must not just skip the converter guard.

Keep final videos together in exports/. After per-animation text approval,
create safe new Title-based delivery copies, for example:

- <title>-<id>-r003-16x9-4k.mp4
- <title>-<id>-r003-16x9-hd.mp4
- <title>-<id>-r003-9x16-fhd.mp4

Preserve internal scene/render originals, previous packages and user edits. Bind
actual filenames/hashes in metadata.md, with one common English text set for
content shared across included aspects and explicit aspect overrides where
framing changes meaning. HD/4K landscape share text if content is unchanged;
portrait FHD can share only content that is actually visible there. Do not claim
portrait 4K or add 4K to common Title/Keywords merely because landscape is 4K.

## Impact rules

| Change | Required evaluation |
| --- | --- |
| Shared geometry/material/light/motion/seed/FPS/duration | Rebuild/review affected ready-file snapshots for both aspects, invalidating dependent render/metadata results |
| Only portrait camera/profile | Rebuild/review portrait FHD only if landscape independence is proven |
| Only landscape camera/profile | Rebuild/review landscape 4K and its HD derivative if portrait independence is proven |
| Landscape conversion settings only | Reconvert/review landscape HD from unchanged accepted 4K; no Blender rerender |
| Category/Title/Keywords only | Review affected metadata/copies; no render or source rename |

Hash change in a monolithic file is not proof of camera-only independence. Record
validated shared/per-aspect dependency equivalence, otherwise invalidate
conservatively. Partial reviews/readiness are explicit per file/Presentation;
project/batch completion cannot infer the sibling passed.

## Older files and implementation boundary

Existing landscape 4K can follow [existing-render intake](existing-render-intake.md)
without rerendering. An existing portrait 1080×1920 may be accepted as the selected
portrait FHD target after honest imported-provenance/technical/visual/rights review,
without demanding nonexistent 4K. Do not invent historical native-render evidence.
HD-only landscape cannot satisfy the 4K→HD delivery set; report missing 4K, never
upscale or rerender automatically. Legacy `.blend` sources can produce the two
ready files only after authorized MCP inspection/plan review on copies.

A crop from landscape footage is a separately proposed derived-video operation,
not a render from PortraitCam and not automatically an acceptable portrait FHD.
Show crop Preview and provenance and obtain explicit acceptance before any such
operation; never stretch or claim native portrait 4K from an upscale. Portrait
4K, 1:1 and multiple shots remain outside the default scope.

Current configuration/Scene/Preview/Delivery initial-production guards remain
16:9-only despite the broader pure Presentation model. Future implementation must
coordinate two-file snapshot bindings, saved profile checks, independent gates,
MCP backend/frame recovery, direct-vs-derived delivery completion, metadata and
backup/restore. No source/config/CLI/schema is changed by this planning revision.
Start offline tests, then separately authorized real single-item and batch tests.

## Implementation backlog and planned acceptance

| ID | Planned acceptance case (not executed) |
| --- | --- |
| A01 | One project/revision/shot links two distinct ready `.blend` files and cameras to the same reviewed source; originals/Template unchanged |
| A02 | Saved landscape 3840×2160/100% and portrait 1080×1920/100%, exact camera/profile/hash must match before dispatch; mismatch blocks without silent override |
| A03 | Independent still/motion/final/budget approvals release only explicitly selected file/Presentation rows; partial readiness stays explicit |
| A04 | One worker, isolated frame/cache/attempt paths and bounded run budgets; no automatic portrait 4K or second Blender instance |
| A05 | Shared edits stale both snapshots; one-file/manual camera edits cannot be assumed propagated or harmless to the other without verified scope evidence |
| A06 | Landscape HD consumes only accepted encoded landscape 4K; direct portrait FHD requires no 4K or conversion job and never fabricates a converted state |
| A07 | Full decode, actual resolution/percentage, timing/color/loop and human final reviews apply to each actual target; landscape HD also compares to its 4K source |
| A08 | Common/aspect metadata describes actual videos, is reviewed per animation, and never claims portrait 4K; safe copies use aspect/resolution names without CSV |
| A09 | Timeout/cancel/restart reconciles exact file/camera/profile/frame ownership without duplicate render, silent resume or overwritten output |
| A10 | Existing portrait FHD can be reviewed without invented 4K/native history; landscape HD-only reports missing 4K without automatic upscale/rerender |
| A11 | Backup/restore retains shared source plus both saved files, output-type lineage and approval bindings; restored jobs never auto-run |
| A12 | Legacy/new mixed batches report only three planned deliveries per complete animation: landscape 4K, converted landscape HD and directly rendered portrait FHD |

A01–A12 are planned requirements, not completed tests or real Blender capability.
