# Phase 3 readiness and implementation report

Observed 2026-11-29 (Asia/Bangkok), current StockVideoStudio checkout. The user authorized Template/Scene implementation and tests, without installations or Phase 4, and confirmed the required Blender/source files are unavailable.

**Result: service implementation is delivered; actual Phase 3 acceptance is blocked.** No real Tunnel .blend was inspected, master certified, actual-reference-backed scene constructed or real frame rendered. Mock process reports are test fixtures, not acceptance evidence.

## Current readiness

| Prerequisite | Observed state |
| --- | --- |
| Host Python | Existing pinned 3.12.15; macOS arm64; SQLite 3.53.1 |
| Blender | Not on PATH/config; no executable at the checked system/user Applications locations; user confirmed unavailable |
| Actual confirmed Concept/Reference | Still waiting from capability-only Phase 2; no production request selected |
| Tunnel source/textures/linked libraries | Not supplied; assets/, templates/ and projects/ absent in actual checkout at inspection |
| Certified master/build/GPU compatibility | None; no actual inspection/relocated render evidence |
| Live production DB | runtime/studio.sqlite3 remains absent; no implicit initialization/migration |
| Phase 4 Preview/approval | Not implemented or started in this request |

`blender readiness` reports blender_available=false, no approved templates, actual_render_verified=false and phase_3_accepted=false. The recorded blockers are blender_unavailable, actual_request_reference_not_selected and approved_template_unavailable_for_tunnel_route. Presence is not engine/GPU compatibility; no automatic installation or procedural fallback occurs.

## Delivered implementation

- Read-only source intake with explicit selected-file hashes/rights and separate AI-use evidence; relative layout preserved, external roots explicitly authorized, originals unchanged. Passive inventory can discover control/camera names before a full definition is available.
- Toolchain probe and bounded Blender worker protocol, disabled embedded auto-execution, strict engine/build/color checks and driver/simulation/cache/output-node rejection before rendering. No arbitrary script/RNA expression execution.
- Concrete template definition/parameter bounds, dependency inspection, disposable construction and relocated reopen/two-frame smoke protocol. Exact human binding is required before publishing one absent immutable master version; normal production writes still reject master paths.
- Versioned consolidated scene plans bound to actual verified Reference, exact tool/scripts/master/settings, seed, rational timing, checks, budget and source/collection lineage. Human combined-plan approval precedes allocation; interrupted initial allocation can recover known IDs without overriding a later rejection.
- One targeted scene-job execution path using existing single-worker claim, lease, cancel/resume and artifact guards. Template copies/dependencies precede editing; known output copies are registered by expected hashes and published in the existing project manifest. Failed/partial attempts are retained.
- Analytic transform loop contract and built-in Object Reveal/procedural orbit expansion adapters. Native 4K scene settings and later HD Outputs are planning/scene configuration, not rendered final deliverables.
- Narrow phase-3-technical-v001 completion report that retains visual=review_required. Generic scene and all later-stage visual/Preview/render gates remain enforced. No seamless-loop, subjective quality or human Preview approval is inferred from endpoint transforms.
- CLI routes and project blender-director Skill, with the main stock-video-studio entry updated. No new database schema, dependency, global Skill or provider adapter.

See [operation/payload contracts](phase-3-templates-scenes.md).

## Verification

Pinned Python 3.12.15 standard-library suite: **238 discovered, 236 passed, 2 skipped**. Phase 3 adds **33 cases** (30 service/protocol/math/integration cases and 3 CLI cases) to the previous 205-case suite. Skips: existing Windows-only junction case and the opt-in actual Blender reopen/render integration case, because no Blender executable is supplied.

```text
python -B -m unittest discover -s tests -q
```

Executed guard/protocol evidence:

- T06 subset: source layout/hash preservation; explicit external-source scope; missing assets, traversal, symlinks, changed hashes/toolchain, unlisted dependencies and unsafe file-output nodes rejected; unresolved rights/stale approval block promotion; occupied immutable master version and ordinary master writes rejected.
- Scene construction subset: confirmed Reference/whole-plan required before allocation; mismatch/stale Reference blocks execution; a specified job is claimed without taking an earlier unrelated job; known allocation restarts keep IDs and cannot override a later rejection.
- No-overwrite/recovery: occupied final scene is neither adopted nor overwritten; low disk, failed process, cancellation and broken periodic endpoint retain attempts and never report successful completion; explicit resume creates a different attempt. Process command flags, cancellation/timeout termination, successful/malformed report parsing are tested with process fixtures.
- T07 state subset: integer rotation/oscillation harmonics agree at frames 1 and N+1, frame N differs, reveal remains a start-end operation, invalid engine/settings/parameters/noninteger harmonics are rejected. This is deterministic math/transform evidence, not a perceptual/temporal loop certificate.
- Template/procedural/Object Reveal protocol paths: tests reopen simulated relocated scene/dependency bundles, register known scene outputs and retain pending visual review. Tests mark all mock binaries/reports as synthetic and run entirely within ignored fixture workspaces. They do not decode real .blend bytes or invoke bpy.
- Operator routes: readiness is read-only; missing executables produce redacted errors; import→inventory→inspection→binding→promotion and plan→confirmation→allocation→technical assembly use shared services under an explicitly injected protocol fixture backend. Public CLI has no simulated-Blender mode.

An optional real integration case exists for an explicitly supplied existing executable via SVS_BLENDER_TEST_EXECUTABLE. It must pass actual procedural/reveal reopen/render tests on that host. This still does not replace inspection of the user's actual Tunnel source, approved production Reference and actual relocated Tunnel test render. No executable was downloaded or that test falsely marked passed.

Restricted Skill frontmatter/link validation and source syntax/whitespace checks pass. Full bundled Skill validation still needs unavailable PyYAML, so it was not run or installed. Git audit finds no current tracked runtime/production files; no binaries, fixtures or .blend files are staged by this task.

## Limits and stop point

Blender worker integration and real asset compatibility are **unverified**. Exact action/color/engine APIs, GPU/headless behavior, dependency remapping, shaders and actual render fidelity must be exercised with the selected real build. Admitted version range is not a tested support matrix. Only macOS host/protocol tests ran; Windows/Linux process trees, actual Blender and path behavior remain pending.

The initial adapter supports declared analytic transform controls and two simple built-in probe builders. It does not implement every animation technique, simulations, multi-shot, additional aspects, arbitrary job scripts, final-render resume or Preview/video generation. Whole controlled-object animation is replaced only on a disposable authorized copy; undeclared animation is rejected. Rights/AI fields and actor aliases are trusted local evidence, not automated legal/authentication decisions or platform clearance.

File/hash guards coordinate trusted local service writers, not a hostile-process/OS sandbox. Imported native files may reference external data on load; inspect trusted explicitly supplied assets and resolve out-of-root paths before rendering. Disk checks are estimates/post-checks, not a hard quota. Local backups remain same-disk protection. Later revisions/rebinding require the existing explicit revision-review workflow; initial allocation does not rename/adopt unrelated projects or silently refresh old human decisions.

To finish actual Phase 3: supply/install Blender under separately authorized setup, propose/import and confirm the real Concept/Reference, supply the Tunnel .blend with licensed textures/libraries, inspect/adapt a copy and approve an immutable version/whole plan, then build/reopen/render actual Tunnel diagnostic frames and the two expansion probes. Keep originals unchanged and record the tested toolchain. Do not mark Phase 3 exit criteria complete until that evidence exists.

No dependency/tool installation, live production initialization, asset migration, original/master edits, actual media generation, Git commit/push or Phase 4 work occurred in this delivery. Stop here with actual production blocked and the missing prerequisites recorded.

## Later user direction

The user postponed actual Phase 3 Blender work, then authorized [Phase 4 system/tests first](phase-4-readiness.md). This report remains the historical Phase 3 evidence: its actual acceptance is still blocked and was not completed by the Phase 4 fixture work.


Blender transport update (2026-11-29): the user requires [MCP communication](blender-mcp.md). Server/add-on selection, guarded adapter migration and MCP acceptance are additional pending prerequisites. Earlier direct CLI/subprocess results do not prove MCP readiness; do not use them as a fallback. No installation, connection or actual Blender operation is authorized by this decision. Manual Upload remains unchanged.
