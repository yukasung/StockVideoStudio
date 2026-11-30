# Landscape 4K and portrait Full HD in one project

Accepted planning revision, **2026-11-30 (Asia/Bangkok)**. For an animation approved for both separately rendered aspects, the project
has two saved render-ready Blender files from the same reviewed source revision:
landscape 4K and portrait Full HD. Aspect selection is per job, not mandatory for all files. This **supersedes
portrait 4K→HD and the blanket prohibition on HD rendering** in earlier plans.
Landscape HD still comes exclusively from its accepted encoded landscape 4K.
This is documentation only: no configuration, runtime guard or capability is
changed, no dependencies/MCP connection/Blender launch or actual render occurs.
MCP-only and manual website upload one file at a time without CSV remain.

## Landscape-first batch sequence

For the selected image set, build/save the **whole landscape Blender scene batch
first**, with actual-scene still Previews. Preserve user still approval before
animation, then complete landscape animation and full-motion Preview production
for eligible members. Only after those passes return to **one animation at a
time** for portrait triage. Do not require a portrait-method decision to begin
landscape scene construction or automatically generate second files for the set.
Record incomplete/failed members and their blockers instead of claiming the
requested count is complete. See [batch sequence](batch-template-production.md#landscape-first-batch-ordering-latest-agreed-sequence).

At triage choose landscape-only, buyer-rotation-sufficient, separate portrait FHD,
or revise/defer. Create a portrait `.blend` only after that member's scope is
confirmed; review its still and full-motion Preview before final rendering.
Landscapes and portraits enter final render only through an explicit selected
file/profile/budget authorization. Completing either construction pass does not
start final rendering. Existing-file intake can begin at its appropriate actual
review stage; do not regenerate scenes just to imitate these construction passes.

## Per-job aspect selection and portrait suitability

Clarified user requirement, 2026-11-30: **the stock buyer**, not the operator,
may rotate a purchased landscape video to use it vertically. If our review
confirms this works and the operator accepts the assessment, omit a separate
portrait deliverable. No rotated video is requested back from the buyer, and no
portrait file/job is required merely to demonstrate this downstream use.
Assess each Template/source and actual video separately from the delivery scope.

| Selected route | Required Blender files | Portrait treatment |
| --- | --- | --- |
| Landscape only | One landscape-4K ready file | No portrait deliverable requested |
| Portrait only | One approved portrait-FHD ready file | Requires reviewed portrait composition |
| Both, independently framed | Landscape-4K and portrait-FHD files in one project | Separate file/camera/Preview approvals |
| Landscape, buyer rotation sufficient | One landscape-4K ready file only | Review proves buyer can rotate it; operator confirms no separate portrait product is needed |
| Undecided or unsuitable for rotation | Only independently approved ready work may proceed | Show alternatives; never omit requested portrait or force a rotation automatically |

Proposed fields (not implemented schema): selected_aspects, per-aspect suitability
(unknown/suitable/reframe_required/unsuitable), buyer_rotation_assessment
(pending/suitable/unsuitable), tested direction(s), full-video evidence/hash,
reasons/limits, operator decision and required-output list. A selected portrait
strategy may be not_requested, separate_render, buyer_rotation_sufficient or
undecided. Keep Template supported-aspect declarations separate: suitability of
one animation does not certify every future file using that Template.

For the buyer-rotation assessment, examine the full actual animation as rotated
90° and/or 270°, recording which directions are usable. A viewer rotation or
separately authorized diagnostic preview is review evidence, not a new deliverable
or default production job. Never transform source videos in place. Inspect text,
logos, upright subjects, gravity/horizon cues, framing, motion direction, gradients
and loop transitions. Abstract appearance or a single still does not prove the
whole animation works sideways. Unknown inspection coverage stays pending; the
operator must confirm the evidence and any visual limits before cancelling a
previously requested portrait scope. Frame/scene changes invalidate affected
rotation suitability and require reassessment.

Rotation means turning the full landscape image 90°/270°, not mirroring, cropping,
stretching or generating a new camera view. Landscape HD 1920×1080 becomes a
1080×1920 display when correctly rotated; the buyer performs that choice outside
our workflow. Landscape 4K has different rotated dimensions and is not a native
PortraitCam render. Do not promise every buyer's editing app will handle display
rotation identically; verify actual media properties and describe only supported
facts if such a statement is ever proposed. No crop/upscale or native-portrait
render claim is inferred.

Once buyer rotation is accepted as sufficient, the selected delivery set is
landscape 4K plus its converted landscape HD, with no portrait `.blend`, portrait
render/encode/upload product or pending buyer-return task. Completing this route
requires the usual landscape/video/metadata gates and a current bound suitability
decision; it never requires evidence that a buyer actually purchased/rotated it.
Do not generate portrait-specific Title/Keywords or advertise a supplied vertical
file when only landscape is sold. Any mention of rotation suitability is a
separate exact-text human-reviewed claim, not an automatic keyword addition.

### Two review checkpoints for buyer rotation

Accepted timing, 2026-11-30: first review the **full landscape motion Preview after the eligible landscape
batch Preview pass and before final render authorization**, in normal orientation and the proposed 90°/270° directions.
The operator uses that evidence to select landscape-only/buyer-rotation-sufficient
or request separate portrait planning and review. A still may screen composition,
but cannot approve temporal/loop suitability. Preview acceptance binds the exact
scene/Preview/profile scope; it is a provisional production-scope decision, not
final-delivery rotation acceptance.

After final landscape render and HD conversion, **recheck the actual final 4K
and delivered HD clips before metadata approval/local preparation**. Record
direction-specific visual/motion/loop evidence and operator confirmation against
those exact file hashes. Preview approval cannot substitute for this final check.
If final checks fail, preserve files and pause the rotation suitability claim and
affected preparation; propose revised scope or corrections without automatically
starting a portrait render. A valid landscape-only alternative requires the
operator's explicit decision, not a silent waiver of the failed assessment.

For already rendered videos, perform the equivalent full-video rotation assessment
during existing-render intake/review, and review any subsequently created HD before
final preparation. No new Blender render is required to perform that inspection.
These are planned review checkpoints, not executed inspections or implemented gates.

## Files, profiles and provenance

Keep project → shared revision → one shot → selected Presentations → outputs. Do not
split one animation into unrelated projects. Preserve the Template/master and
reviewed shared source. Example absent filenames for a render-ready snapshot:

| Presentation | Separate Blender file | Saved camera/settings | Delivered videos |
| --- | --- | --- | --- |
| Landscape 16:9 | scene-r003-16x9-4k.blend | LandscapeCam, X=3840, Y=2160, Percentage=100% | Render 3840×2160; convert that accepted video to 1920×1080 |
| Portrait 9:16 | scene-r003-9x16-fhd.blend | PortraitCam, X=1080, Y=1920, Percentage=100% | Render 1080×1920 directly; no portrait 4K or downscale job required |

Camera/file names are examples, not names to overwrite. For the independent-both route save both as new unique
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

1. Confirm source/Template/reference plans and landscape profiles first, keeping
   portrait decisions pending while the landscape batch is built. After the
   landscape Preview pass and per-member triage, confirm any additional portrait
   scope/profile. When both are independently rendered, save files separately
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
| A01 | An independent-both project/revision/shot links two distinct ready `.blend` files and cameras to the same reviewed source; originals/Template unchanged |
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
| A12 | Independent-both jobs have three selected deliveries; landscape-only/portrait-only/buyer-rotation-sufficient jobs use their own explicit required-output list without dummy files or unnecessary renders |
| A13 | Suitability and selected delivery aspects are distinct; unknown/unsupported portrait waits for a user decision and no default forces two files/cameras |
| A14 | Review full motion Preview/directions before render-scope authorization, then recheck actual final 4K and HD before metadata/preparation; exact operator decisions cannot be inherited from Preview to final files; no buyer-return or unsupplied-portrait claim |
| A15 | Completion follows selected required files and bound buyer-rotation decision, never buyer behavior; scene/video changes stale suitability, while a separately selected missing/rejected portrait stays pending |
| A16 | Landscape batch scenes/stills are built before normal portrait triage; still-approved landscape motion Previews precede the one-file-at-a-time decision inbox; only selected portraits create extra files |

A01–A16 are planned requirements, not completed tests or real Blender capability.
