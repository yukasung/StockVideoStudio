# Validation and acceptance

Status: proposed checks, not test results. Phase 0 document verification is separate from future production validation.

## Gate outcomes

Each check returns `pass`, `fail`, or `review_required`, with input hashes, tool/check version, measurements, thresholds if applicable, and evidence. A stage advances only when mandatory technical checks pass and required human decisions are present. Never convert a subjective unknown into an automated pass. Warnings are visible and have an explicit owner/disposition. “Seamless” is a verified claim per output revision, not an assumed property of a template name.

## Reference verification

Verify image decoding, dimensions/aspect, standalone composition rather than a collage, absence of obvious watermarks/logos/unwanted text, provenance/rights completeness, and relation to the original concept. Analyze camera/composition, geometry budget, materials/lights, practical Eevee techniques, animated elements, motion path, periodic strategy, and expected deviations. Flag infeasible volumetrics/simulation details before creating a scene. Inspect similarity candidates alongside reference and concept; independent authorship cannot be proved by a low score. Human confirms MVP feasibility/rights and selected reference.

## Loop methodology

For proposed 10-second 30 fps MVP, `N=300`. Evaluate periodic state using phase `((f-1) mod N)/N`. Deliver frames 1 through N, not N+1. A validation-only frame N+1 corresponds to the same periodic state as frame 1; it is never appended to the final video. Wrapping a camera/object abruptly is acceptable only if the visible scene and temporal effects remain continuous.

Check object transforms, camera/lens, materials, emission, lights, procedural noise/time inputs, particles/instances, and any compositing. Random choices use recorded seeds and periodic fields. Stateful simulation needs a proven periodic bake; MVP should prefer analytic periodic motion. Test temporal accumulation, motion blur and history warm-up on the selected Eevee build; transform equality alone is insufficient.

Measure frame 1 versus validation-only frame N+1 using identical rendering conditions and a documented image metric. Also compare the actual wrap transition N→1 against neighboring transitions (including motion direction/speed and brightness). First and last delivered frames are adjacent samples, so they should not be required to be identical. Duplicate endpoints can create a visible pause even when an endpoint metric passes.

Thresholds are calibrated in Phase 4 using a known-good tunnel and deliberately broken variants; record values and metric version in configuration. Until calibrated, loop result remains `review_required`. No universal SSIM/pixel-difference cutoff is asserted here. Inspect repeat playback for at least three cycles at normal speed and at the seam, in both preview and final delivery encodes. Human visual review is mandatory for the first MVP.

## Visual and technical quality

Inspect reference-to-scene fidelity without requiring literal reproduction. Look for clipping, z-fighting, aliasing, banding, flicker, sudden exposure/color changes, distracting noise, broken geometry, visible instance wraps, watermarks/text, and near-duplicate composition. Review stills at delivery resolution plus whole-video playback; a few sample frames cannot establish temporal quality. HD must remain clear after downscale.

Probe actual video properties: codec/container/profile, pixel format, dimensions, progressive scan, square pixels, exact rational FPS, decoded frame count, duration, color primaries/transfer/matrix/range, bitrate where constrained, and unwanted audio streams. Fully decode each final output; a zero encoder exit code or FFprobe header alone is insufficient. Check duration against N/FPS with an explicitly chosen timebase tolerance; the proposed N=300 at 30/1 implies 10 seconds and exactly 300 delivered frames. Validate loop again after encoding/conversion because timing or duplicated frames may change the seam.

Native 4K evidence includes scene/render settings and frame dimensions, not merely the encoded resolution. HD conversion retains source timing/content and source checksum. Metadata must list actual measured properties separately for both variants. A profile mismatch blocks target-platform readiness even if generic technical validation passes.

## Behavioral acceptance cases

| ID | Scenario and expected result | Requirements |
| --- | --- | --- |
| T01 | Relocate a fixture workspace; relative paths still resolve. Attempt `..`, absolute outputs, symlink/junction escape, unsafe slug/case collision, and occupied filename; reject without changing existing bytes | R01, R09, R22 |
| T02 | Add an enabled category/subcategory through valid JSON; plan uses it without core code changes. Invalid IDs or retired/new content mismatch produce clear errors | R03 |
| T03 | Studio routes concept, reference, Blender, validation, render, conversion, metadata, publisher tasks. Direct specialist/CLI mutation still uses state guards; no duplicate responsibility implementation | R02, R04 |
| T04 | Exact concept hash/signature collides and is rejected/resolved before generation. Similar palette/composition/motion flags human review; distinct concept proceeds with recorded evidence. Batch reservation prevents race | R05, R16 |
| T05 | Provider absent saves prompt and waits. Corrupt image, collage, missing provenance, infeasible scene, rejected/unconfirmed reference each prevents Blender project/master copy. Approved valid standalone reference allows transition | R06, R07, R11 |
| T06 | Copy master then construct scene; before/after master hashes match. Existing scene/reference/video hashes survive retries and revision. Missing dependencies or incompatible master block safely | R08, R09, R22 |
| T07 | Known-good periodic scene passes calibrated metrics and human repeat playback. Broken endpoint, nonperiodic light, camera jump, duplicate endpoint and flicker fixtures fail or require review; final encode checked separately | R10, R11 |
| T08 | Missing/rejected preview approval prevents final render. Changing scene/seed/reference/profile invalidates relevant approvals. Required human approvals cannot be created by automated validator | R12 |
| T09 | Interrupt render after some complete frames; resume reuses only verified matching frames. Partial/corrupt frames render to new paths. 4K and HD fully decode with expected timing/resolutions; original checksum unchanged | R13, R16 |
| T10 | Metadata grounded in actual video; relevant ranked English keywords only, no padding, actual filenames/variant properties, one active metadata.md. Missing/stale platform rules, over-limit keywords, false loop claims, unresolved rights/AI classification block readiness | R14, R15, R17 |
| T11 | Kill worker before/after artifact and DB commits, expire lease, cancel batch member, alter input key, encounter DB lock. Reconcile without duplicate process, false success, overwritten artifacts, or lost history | R16 |
| T12 | Manual preparation/CSV/status makes no upload/submit calls. Retired real transport and account/send CLI routes are blocked. Human-reported outcomes require exact package/evidence bindings; old uncertain receipts remain inspectable without resend | R18, R22 |
| T13 | Git dry-run inspection includes source/docs/skills/catalogs/prompts/tests and selected LFS binaries; excludes all production projects, runtime DB/WAL/logs, platform records, local config/secrets | R19 |
| T14 | Restore consistent SQLite snapshot plus selected project/template/config/asset versions in an isolated workspace. Integrity/FK/hash checks pass, paths work, incomplete jobs recover, approval/external uncertainty remains explicit | R20 |
| T15 | Approved legacy import dry run inventories licenses/hashes/dependencies and collisions; copy-based trial changes no original path/bytes. Missing approval prevents migration entirely | R21 |

Use small synthetic fixtures for guard and failure tests. Do not generate production media just to test Phase 1. Real Blender/FFmpeg tests begin when those tools and production scope are authorized. Network behavior uses mocks until exact external-action authorization exists.

## First MVP acceptance checklist

- One new project in month/id-slug layout with cybersecurity stored as metadata, original concept and history/similarity evidence.
- One verified standalone reference with saved prompt, analysis, provenance, rights disposition and human confirmation before Blender production.
- Exact immutable tunnel master version; copied scene and deterministic periodic animation with no broken dependencies.
- Still/video previews; calibrated loop/visual checks; human approval bound to current scene/profile.
- Native 3840×2160 and derived 1920×1080 outputs at the approved profile; no resolution subdirectories; complete decode and final-loop review pass.
- English title, description, ordered relevant keywords, category/subcategory/type, descriptive filenames, actual technical properties, loop/disclosure status and platform notes in one metadata.md.
- Generic metadata explicitly approved with exact output/text/order bindings; rights review complete. Record generic_prepared while target platform remains undecided. Platform-specific prepared status requires selected current profile and resolved disclosure/eligibility.
- History contains stage successes/failures and approvals; interruption/resume demonstrated; original/master files untouched; backup/restore drill passed at least once before MVP sign-off.
- No automatic upload in MVP and no automatic submission in any phase.

A video that merely renders is not MVP completion. Missing human review, unresolved generic factual/rights issues, absent HD derivative for the approved 4K MVP, or unrecoverable history fails the exit gate.

## Interview acceptance additions

| ID | Scenario and expected result | Requirements |
| --- | --- | --- |
| T16 | Rename category/change collection without moving project files. Variant gets a new project/source link. Shared motion change invalidates all dependent presentations; camera-only change only proven affected aspect; text edit never rerenders. Library update requires consent/new revision; source references require fresh variant confirmation. | R25, R26 |
| T17 | Preserve user keyword source; spelling/synonym changes appear in draft diff; partial approval excludes pending terms. Category+Motion dedup retains provenance. Job-only term approval does not promote to Master. Two titles and primary/supplementary candidates differ from selected export; approved order survives comma export. Common text only covers delivery aspects' intersection; generic status never means platform-ready. Adobe first 10 display Thai rationale without padding. Known false claim blocks metadata export; library edit reports impact without silently rewriting old text. | R27–R29 |
| T18 | New-script route blocked before user confirmation; no embedded script execution. Over-budget estimate prompts alternatives and confirmation; no silent quality reduction. Technical failure cannot receive artistic waiver. Tunnel reaches full generic MVP; Object Reveal and new procedural route reach reviewed Preview using shared style/components where compatible. Missing Tunnel source blocks Phase 3, not Phase 1. | R26, R30 |

Whole-clip inspection gaps must be explicitly assigned to human review. Approved metadata binds actual video hashes and English text/order; Thai explanation is review material, not exported keywords. Intentional visual exceptions retain reason/scope/approval. Category classification alone never justifies a security/threat keyword.

Phase 1 covers model/state/guard subsets of T16–T18 with synthetic data only. Real visual/engine/frame tests wait for authorized production phases. Cycles, additional aspects, simulation and multi-shot need separate future acceptance evidence; the three initial scenes do not prove universal animation support.

## Phase 4 implementation and evidence

The [Preview contract](phase-4-previews.md) implements deterministic sampled RGBA metrics, separate endpoint/wrap checks, labelled calibration controls, full-decode/timestamp verification and explicit whole-clip/native-still/repeat-play human records. It does not prove visual quality with a scalar metric. [Executed fixture evidence and remaining real-tool limitations](phase-4-readiness.md) are separate from the proposed checks above. Known technical failures cannot receive an artistic waiver.


## Phase 5 acceptance boundary

T09/T11 now have synthetic render/recovery/conversion tests in tests/test_renders.py and tests/test_renders_cli.py. Failure injection covers frame/encode interruption, corruption, commit gaps, budgets, cancellation and approval bypass. These do not certify real process kill/restart or actual 4K/HD quality. Full real-tool and human comparison acceptance remains required by [Phase 5 readiness](phase-5-readiness.md).


## Phase 6–8 system verification

T10/T12/T17 and batch/recovery portions of T04/T11/T14 are exercised in tests/test_completion.py with synthetic media and mocked transport. Tests cover review bypass, exact selected English order, Master alias dedup, factual holds, immutable version bindings, overview recovery, policy/disclosure expiry, fixture isolation, bounded requests, restored uncertainty, secret-free curl arguments and child timeout/stop behavior. Most new-stage cases isolate already-tested Phase 5 through verified fixture attestations; a separate unpatched chain validates integration. Actual MVP/template/remote exit criteria are unchanged and remain listed in [readiness](phase-6-8-readiness.md).


Current upload policy (2026-11-29): the user uploads/submits manually in Adobe Contributor Portal. SFTP/programmatic transport and its account/authorization CLI routes are retired. Local metadata/video/CSV preparation and human-reported outcome records remain active; historical code/receipts are retained. See [manual upload contract](phase-8-adobe-upload.md).

## Planned Template-batch acceptance

Use [B01–B10](batch-template-production.md#planned-acceptance-cases-not-executed) for ten-image Template intake, still/motion review barriers, exact render subsets, one-worker scheduling, finite retries, shared-failure pauses, crash/session reconciliation, HD derived exclusively from encoded validated 4K, sequential metadata approval and safe Title-based delivery copies. Cases remain unexecuted; existing fixture tests do not establish persistent unattended Blender readiness. Actual endurance acceptance also needs authorized power/sleep/session checks, resource measurements and a real media recovery drill.

## Planned legacy Blender acceptance

[Cases L01–L10](legacy-blender-intake.md#planned-acceptance-cases-not-executed) extend T01/T05/T06/T08/T10/T14/T15 with nullable-category pre-project intake, explicit-path read scope, immutable originals and verified copies, duplicate reporting without deletion, missing-tool/dependency blockers, evidence-grounded Category proposal/confirmation, stale approval impacts, separate Template promotion and production gates, backup recovery and no-CSV Manual Upload. All are unexecuted planning cases. No real legacy files have been supplied/inspected or assumed safe.

## Planned existing-render acceptance

[V01–V12](existing-render-intake.md#planned-acceptance-cases-not-executed) extend technical/media, Category, lineage and no-overwrite checks for finished videos: no implicit Blender rerender, bounded selected-source copies, full decode, honest unknown native/rights history, per-animation Category/metadata decisions, encoded-4K-only HD, retained legacy HD with unverified lineage, HD-only blockers, safe Title delivery copies and backup recovery without CSV or automatic upload. All remain unexecuted planning cases; no actual videos were inspected or converted in this documentation task.

## Planned dual-aspect acceptance

[A01–A12](dual-aspect-presentations.md#implementation-backlog-and-planned-acceptance) add independent camera/still/motion approval bindings, exact aspect render-set authorization, frame-cache isolation, conservative shared/camera-only impact checks, landscape encoded-4K-to-HD lineage and direct portrait-FHD render evidence, per-aspect final loop/technical/human review, actual-visible common metadata and safe delivery copies. Validate legacy/crop provenance and backup/recovery too. These cases are unexecuted; recognizing 9:16 in the pure model does not certify current configuration/Scene/Preview/Delivery support. No Blender/real-media tests are run in this documentation task.

## Revised two-file/asymmetric profile acceptance

Use the revised [A01–A12](dual-aspect-presentations.md#implementation-backlog-and-planned-acceptance): two distinct ready `.blend` snapshots share source-revision provenance, but each saved camera/dimensions/100% scale/hash must match its job before dispatch. Landscape HD derives only from accepted encoded landscape 4K; portrait 1080×1920 is directly rendered with no required 4K/conversion job. Test independent approvals, one-file/manual edit impacts, frame/path isolation, all three deliverables and truthful imported provenance. Earlier all-aspect HD-from-4K acceptance applies only to derivatives/landscape and is superseded for portrait. These are unexecuted planning checks; no runtime test results or portrait capability is claimed.

## Optional aspect/buyer-rotation acceptance amendment

[A13–A15](dual-aspect-presentations.md#implementation-backlog-and-planned-acceptance) distinguish source capability, selected products and full-animation buyer-rotation suitability. Check usable direction(s), upright/text/gravity/motion/loop limits, evidence hashes and operator decision; unknown/failed assessment cannot silently drop portrait. Accepted buyer-rotation-sufficient produces only landscape 4K→HD and no portrait/return-video job or buyer-action dependency. Changes stale suitability; metadata must not advertise an unsupplied vertical file. These are unexecuted planning checks, not proof any current animation is rotatable.

## Landscape-first batch acceptance amendment

[B11–B13](batch-template-production.md#additional-planned-batch-acceptance) and A16 in the [aspect contract](dual-aspect-presentations.md#implementation-backlog-and-planned-acceptance) require landscape scene/still construction across the selected set before normal portrait triage, still approval before animation, completed eligible landscape motion Previews before per-file decisions, no automatic extra portrait files and explicit final render authorization. Pending portrait method does not block landscape construction; failed members are reported as shortfalls, not invented completions. These remain unexecuted planning checks.
