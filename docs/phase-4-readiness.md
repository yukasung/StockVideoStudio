# Phase 4 system/fixture readiness report

2026-11-29 (Asia/Bangkok), current StockVideoStudio checkout. The user postponed actual Phase 3 Blender work and requested Phase 4 first, following the agreed system/fixture scope.

**Delivered: Preview package, calibration, validation and human-review services. Actual Phase 4 acceptance remains pending.** This does not complete real Phase 3, fabricate a Scene, approve a real Preview or authorize Phase 5.

## Actual readiness

| Item | Observed state |
| --- | --- |
| Python / libraries | Existing Python 3.12.15; standard library only; no dependency installation |
| Blender / actual Phase 3 | Still postponed; no actual accepted Scene/reference/master |
| FFmpeg / FFprobe | Not found by the Preview readiness command; nothing installed |
| Production database | runtime/studio.sqlite3 remains absent; no implicit initialization |
| Production calibration / previews | None created or approved; only explicit fixture-scoped tests |
| Actual three-scene Preview acceptance | Tunnel, Object Reveal and procedural real media still waiting |
| Phase 5 | No final-render/conversion executor started or implemented by this request |

Readiness reports actual_preview_accepted=false. Actual Preview generation remains a producer handoff and still requires the actual registered Scene and current Reference/plan. Full-decode validation requires existing supported tools; fixture calibration is rejected by the public production inspector.

## Implemented behavior

- Versioned raw RGBA-grid loop metrics, separate diagnostic endpoint/wrap/pause/direction/brightness checks and retained measurement series. Unknown/subjective observations remain review_required.
- Frozen labelled calibration evidence with good and deliberate negative cases, rechecked human confirmation and absent-only approved profile ID/version records. No synthetic/universal production cutoff is shipped.
- Guarded Preview request/round tied to Scene/presentation/profile, with no dummy media or producer execution. Initial metric/video size is 320×180; a separate delivery-resolution PNG still is required.
- Existing FFprobe/FFmpeg adapter verifies dimensions/codec/pixel format/scan/SAR, exact rational FPS/count/duration and per-frame timestamps, then decodes every video frame into absent PNG outputs. Probe-only evidence cannot pass full-decode requirements.
- Snapshot incoming video/still/endpoint before validation; later producer edits cannot replace those validated bytes. Register immutable media/frame/diagnostic/report/package artifacts through the existing no-overwrite repository.
- Pause for whole-clip/native-still/reference/quality review and at least three loop repeats. Exact scope-bound human review and named interpretation/gap reasons are required; known technical failures cannot be waived.
- Reject stale/changed media, Scene/camera/profile and later human rejection. Metadata-only revisions can preserve review; a new Preview round needs its own media/review. Interrupted completion can reuse the known saved human record without inventing approval.
- Existing Preview completion/result guards and future render Preview-gate bindings check the human record. Render-budget approval remains independent; Preview approval never starts final rendering.
- Project renderer/validator Skills and primary entry routes/docs updated. Existing schema 3, artifact/claim/cancel/lease/backup services are reused; no schema 4 or new framework.

## Executed evidence

Pinned interpreter full suite: **268 discovered, 265 passed, 3 skipped**. Phase 4 adds **30 cases** to the prior 238-case baseline. The Preview suite is also rerun after the final bounded-input/per-frame cancellation guards.

```text
python -B -m unittest discover -s tests -q
python -B -m unittest discover -s tests -p 'test_previews*.py' -q
```

Skips are actual Windows junction handling, actual Blender reopen/render and opt-in actual FFmpeg integration. No skip is represented as a real render/decode pass. Restricted Skill frontmatter, local links and Python syntax/whitespace checks are separate from these counts. Full bundled Skill validation still needs absent PyYAML; it was not installed or run.

| Acceptance area | Executed fixtures |
| --- | --- |
| T07 metric subset | Good periodic endpoint with nonidentical last delivered frame, broken endpoint, pause, wrap jump, brightness change and reversed signed deltas; start-end omits loop checks |
| Calibration | Missing negative controls, stale binding, corrupted frozen evidence and nonfinite thresholds rejected; original edits do not change snapshot; occupied approved version never overwritten |
| Media facts | Extra N+1 count, duplicate timestamps, wrong FPS/size/unknown scan and audio rejected; absent tools do not trigger install |
| Human gate / T08 subset | Metrics alone cannot finish Preview; incomplete whole-clip/seam/repeat checks blocked; technical endpoint/light-state errors cannot be waived; interpretation/unmeasured-state flags need packet-specific reasons |
| Staleness / impact | Changed video/old binding and later rejection block reuse; metadata-only revision preserves binding; camera change invalidates; new Preview round has no transferred approval |
| Downstream | Preview-gate binding includes current human record; rejection/reapproval makes old render Preview decision stale; no render worker can claim without its independent budget decision |
| Recovery / no-overwrite | Decoder failure/cancel retain attempts; saved human approval completes after interruption; pending and approved packages/profile evidence restore from backup; later producer edits do not alter frozen inputs |
| Operator surface | Read-only readiness/pending inspection, publish→inspect→review→status and profile binding use shared services with an explicitly injected test inspector; missing DB is not initialized and errors omit raw inputs |

All Scene/media bytes, rights assertions, tool responses, actors, profile scopes and estimate/render request records in tests are explicitly synthetic. Small fixture project models do not certify delivery-resolution production quality. Fixtures are retained only in ignored runtime/ workspaces. The public CLI cannot select the injected fixture media inspector. No actual master, original reference or production video was modified.

## Limits and handoff

The metric is a sparse raw-sample heuristic, not perceptual quality/optical flow/color management. High-detail/temporal artifacts may be missed. Native still and entire-video human inspection remain required. Producer-declared conditions/state coverage and actor aliases are trusted local evidence, not authenticated provenance or automatic Blender-state verification. Unknown coverage must stay visible and assigned to human inspection; intentional exceptions are scoped to the exact packet.

PNG support remains bounded non-interlaced RGB/RGBA 8-bit. Native review stills are PNG; JPEG still conversion and larger metric/video profiles need later adapters/calibration. Current processing has bounded inputs/time, not an OS disk quota/sandbox. Existing tool integration, real render conditions, actual appearance and platform eligibility are unverified. Only macOS host/fixture execution has evidence; Windows/Linux real processes/tools still need runs.

The opt-in SVS_TEST_FFMPEG=1 test can exercise an already installed tool pair with an encoded synthetic clip; it was skipped here. It does not certify the real three-scene previews or activate a production profile. Actual Phase 4 still needs resumed authorized Phase 3, real Scene/reference/assets, real matched calibration evidence/tools, generated previews and explicit human review of each required presentation.

No installation, paid provider, actual Blender work, actual Preview generation/approval, final rendering, asset migration, automatic submission, Git commit/push or Phase 5 work was performed. See [operation contract](phase-4-previews.md).
