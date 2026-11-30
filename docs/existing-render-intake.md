# Existing rendered video intake without rerendering

Latest profile amendment (2026-11-30): [separate ready files](dual-aspect-presentations.md) use landscape 4K→HD and direct portrait 1080×1920. References below to required 4K/derived HD apply to landscape/conversion profiles, not an approved portrait FHD target. Existing portrait FHD can be reviewed without invented 4K/native-render history. Originals, per-animation approvals and no-CSV Manual Upload are unchanged.


Accepted planning update, 2026-11-29 (Asia/Bangkok). Receive animations already
rendered by the user, validate the existing video, derive HD from approved 4K
and review Category/Title/Keywords one animation at a time. Preserve originals.
This is a **planned intake path**, not an implemented video importer, schema
migration or permission to inspect/copy/convert actual files. No source paths
have been supplied in this documentation task. No installation, MCP connection,
Blender launch, video conversion or production is performed here.

## Separate from scene construction and final rendering

Start an existing video at `video_review_pending` (รอตรวจวิดีโอ), independently
of `awaiting_category` when its content category is unknown. These are proposed
pre-project intake labels, not new implemented enums. Keep confirmed Category
null until the user confirms a valid catalog choice; never force an unknown ID
into current Project APIs. A file being present or previously rendered is not
evidence that it passed delivery/rights/metadata review.

The existing [legacy Blender intake](legacy-blender-intake.md) remains available
if the user later wants to inspect/edit its source scene or propose a Template.
An existing video does not require opening a `.blend`, generating a new still
from Blender, rebuilding a Template, or recreating render jobs merely to inspect
its content. An optional source `.blend` link is provenance, not authorization
to open it. Do not fabricate historical Concept/Reference, scene settings,
Preview/budget decisions, Template lineage or successful render jobs.

Existing Phase 5/6 services currently expect guarded render/scene/job evidence.
A future import-specific artifact/review contract must integrate validated video
intake without forged upstream jobs or bypassed current checks. This document
does not make existing `render`/`metadata` commands accept arbitrary files.
Any later scene edits or rerenders must use the usual production gates and MCP.

## Operator workflow

| Step | Action and evidence | Human/check boundary |
| --- | --- | --- |
| Selected inventory | On explicitly authorized paths, record actual video filenames, sizes, hashes, timestamps, supplied source/rights/AI notes and optional `.blend`/4K/HD relationships | Do not scan arbitrary drives, move/rename sources, merge duplicates or trust resolution labels |
| Verified workspace copy | After explicit copy scope, copy selected bytes to new absent workspace intake paths, preserving source hashes and failed attempts | Detect source changes and escaping links/aliases; do not overwrite an existing original, snapshot or video |
| Technical video inspection | Use already available FFprobe/FFmpeg services for measured stream properties and full decode of the existing file | Missing tools leave inspection pending/blocked, with no installation, Blender fallback or automatic repair/transcode |
| Visual delivery review | Present actual full-video playback and representative extracted frames; inspect motion, colors, artifacts and repeat seam if applicable | User accepts/rejects that exact video/report binding; tools must state temporal/visual limits honestly |
| Category review | Propose Category with Thai reasons from the video, independent Motion/Style/Technique and unresolved claims | Review one animation at a time; reject/defer leaves awaiting_category; no filename-only classification or auto-enabled Master |
| Derive/review HD | For accepted technically valid 4K, explicitly authorize downscale/transcode to a new HD file; record source artifact/hash and conversion profile | Compare timing/content/colors, full decode and human review of HD; preserve the 4K source |
| Metadata review | Show approved video evidence, confirmed Category, two English Titles, Description and main/optional ranked Keywords with Thai rationale | User approves exact English text/selected order for this animation before the next review item; identical-content 4K/HD share text |
| Local delivery | Create new Title-based delivery copies after approval and map metadata.md to exact video filenames/hashes | No CSV; the user uploads one video at a time, enters website fields and submits personally |

The Category and metadata decisions may be shown in one per-animation review
packet, with separate explicit decisions/bindings. Category confirmation does not
approve the Title/Keywords, and metadata review cannot resolve a failed mandatory
technical or rights check. Revisions preserve the user's edits and prior packets.
Changing only Category/text does not trigger render or alter accepted video bytes.

## Technical and provenance checks

Measure actual container, video/audio streams, dimensions, pixel aspect and
progressive/interlace flags, rational FPS/timebase, decoded frame count, duration,
codec/profile/pixel format and color metadata. Reuse existing validators and
versioned profiles; fully decode the video rather than accepting a header or
filename. Missing/inconsistent properties or decode failures remain explicit
blockers; do not silently label an unknown color space as verified SDR or fix
problems by overwriting the video. Target-platform rules are checked only when
actual platform preparation is requested, using current official sources.

An encoded 3840×2160 file proves measured encoded dimensions, **not native 4K
rendering** or absence of upscaling. Record native-production evidence if known
(verified source settings/frame evidence or supplied documented history); if
unknown, label it imported 4K-dimension video with native provenance unknown.
Do not claim a native render or 3D technique merely from resolution, codec or
`.blend` filename. Keep unresolved factual claims out of metadata; unresolved
rights/AI provenance may block platform-ready preparation and must not be invented.

For loop claims inspect the actual encoded wrap transition and full repeat
playback, following [validation](validation.md). A few thumbnail frames cannot
certify temporal quality. The existing `3D`/`3D animation` and `vj loop` rules
still require applicable evidence and per-animation approval. If tools cannot
inspect a detail, record it as requiring human review rather than automated pass.

## Variant handling and HD lineage

| Available files | Planned handling |
| --- | --- |
| 4K only | Verify the existing video, obtain delivery/conversion scope and derive HD from that encoded 4K; do not rerender Blender |
| 4K plus HD | Validate both; reuse HD only with verified relationship evidence and human comparison, not just similar names/duration. If lineage is missing, propose a new HD conversion from the accepted 4K; retain the old HD |
| HD only | An existing portrait 1080×1920 can be reviewed as the approved portrait FHD target without 4K. Landscape HD-only cannot satisfy landscape 4K→HD; report missing 4K. No upscale/native-4K claim or automatic rerender |
| Invalid/incomplete video | Preserve original and inspection evidence, mark blocked, and propose repair/re-encode/rerender options for separate authorization; never run those actions automatically |

Converted HD must be a downscale/transcode of the **validated encoded 4K video file**, not
a Blender render or an encode directly from source frame caches. Record source
4K artifact ID/hash, exact conversion settings/tool versions, new HD hash,
frame timing/count/content comparisons and human delivery decision. This route
uses human source-video approval before conversion; no provisional review waiver
is introduced. Missing/changed/rejected 4K invalidates downstream selection and
requires new conversion/review scope, never overwriting either variant. Imported
4K with unknown native provenance does not acquire native proof through conversion.

## Proposed records and implementation order

Keep a stable intake ID, `origin=existing-render-import`, immutable source/copy
bindings, optional legacy scene links, supplied unknown provenance, technical
reports, visual review records, independent classification proposal/decision,
variant lineage, final metadata approval and delivery-copy mapping. Scene identity
may be unknown; do not fabricate a scene hash to fit existing production models.
Source locators stay local and outside Git/shared logs; workspace artifacts use
portable relative paths. Media/binaries remain untracked pending the approved
LFS strategy; include real intake/evidence in the production backup plan.

1. Design offline video-intake/variant contracts and fixtures, independent of
   historical render-job fabrication; preserve current Project/category checks.
2. Add selected-path inventory/verified copy and existing-tool inspection,
   including decode/technical errors and retained partial attempts.
3. Implement explicit import-video technical/visual acceptance plus Category
   proposals and human decisions; integrate existing conversion validators with
   encoded 4K lineage, without lowering normal production job guards.
4. Add per-animation metadata review/local copies through existing shared rules,
   then fixture acceptance and separately authorized real-file/backup recovery
   acceptance. No install or Blender operation is needed for video-only validation
   if the required media tools are already available.

## Planned acceptance cases (not executed)

| ID | Required observable result |
| --- | --- |
| V01 | Selected videos start pending review; no Blender launch/MCP call, render job or fabricated historical approval is created to inspect them |
| V02 | Inventory/copy honors explicit source scope, unchanged source hashes, unique targets, link/path guards and retained attempts; duplicates are reported without deletion |
| V03 | Measured properties and complete decode reject corrupt/truncated/mislabeled input; missing media tools block without downloads or repairs |
| V04 | Encoded 4K dimensions with unknown native/AI/rights history remain unknown; no fabricated scene, Reference, native-4K or 3D evidence |
| V05 | User reviews full video/loop evidence; technical failure cannot become pass from subjective approval; stale source/report hashes invalidate decisions |
| V06 | Category proposal/confirm/reject/defer is per animation and independent of metadata approval; null Category never creates an invalid Project |
| V07 | HD converter consumes accepted encoded 4K only and writes an absent output; source bytes unchanged, timing/content/full decode and human comparison required |
| V08 | Existing HD without verified lineage stays unselected for the derived-HD requirement; replacement conversion is proposed, never silently run or overwritten |
| V09 | Accepted portrait FHD needs no invented 4K source; landscape HD-only reports missing 4K; neither triggers automatic upscale/rerender or false native-4K readiness |
| V10 | Exact Title/Keywords approval precedes Title-based delivery copies; per-animation review, 3D/VJ evidence rules and no CSV/manual website upload remain |
| V11 | Category/text-only changes preserve scene/video bytes and require only affected review/package updates, not render |
| V12 | Intake, reports, variant lineage and decisions survive verified backup/restore without auto-running jobs; no tool/API/user credentials in shared artifacts |

V01–V12 are future acceptance requirements, not test results or claims of a
working import CLI. Existing MCP/production readiness limitations remain.

## Landscape/portrait extension for existing videos

See [dual-aspect scope](dual-aspect-presentations.md). Register existing landscape and portrait video variants under the same animation only with verified content/source relationships and separate file/review bindings; similar names alone do not prove they are the same work. Landscape HD comes from accepted encoded landscape 4K; portrait FHD is reviewed as a direct/imported target with no required 4K source. A crop/reframe is separately proposed and reviewed, never automatic or proof of native portrait 4K. Do not open Blender to regenerate missing portrait footage without separate authorization. Current importer/portrait support remains planned.
