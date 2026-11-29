# Phase 1 — executable work plan and implementation status

Updated 2026-11-29 from the accepted [interview](interview-decisions.md). Steps 1.1–1.8 were subsequently implemented under explicit per-step user authorization; see the [acceptance report](phase-1-acceptance.md). This plan does not authorize Phase 2 or dependency installation.

Objective: a safe local foundation capable of representing extensible Blender work and recovering state, before actual scene production. No Blender file inspection is needed to finish this phase. Do not create every proposed directory or database table as a placeholder.

Sequence: 1.1 → 1.2 → 1.3 → 1.4 → 1.5 → 1.6 → 1.7 → 1.8. Each step is a small reviewable delivery; later steps depend on previous exit criteria. Core Skill: stock-video-studio; specialist production Skills are introduced in their production phases. Use skill-creator guidance only when actually authoring the entry Skill.

## 1.1 — Environment and accepted contracts

- **Objective:** Environment and accepted contracts.
- **Scope:** Confirm workspace, interpreter baseline, package/CLI boundaries and all interview changes. Git initialization is already complete; inspect rather than repeat it.
- **Dependencies:** Planning approval; choose Python version before implementation tests. Installs require separate authorization.
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Capability inventory, contract/decision map and proposed dependency list.
- **Acceptance criteria:** Every Phase 1 capability is distinguished from deferred production; no implicit install or render.
- **Test cases:** Read-only tool/version checks; verify clean baseline and no duplicate Git initialization.
- **Risks:** Existing python3 was 3.9.6 at last inspection; Python 3.11+ remains a proposal.
- **Exit criteria:** Approved implementation baseline and explicit unresolved/deferred choices.

## 1.2 — Workspace and file protection

Implemented on macOS under user authorization; see [workspace implementation report](phase-1-2-workspace.md). 24 tests discovered, 23 passed, Windows junction test skipped. Phase 1.3 remains unstarted.

- **Objective:** Workspace and file protection.
- **Scope:** Root resolution, portable relative paths, no-clobber writes, immutable artifacts and safe managed projections.
- **Dependencies:** 1.1
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Workspace service and focused protection tests.
- **Acceptance criteria:** Reject traversal, symlink escapes, unsafe/colliding names; preserve original bytes.
- **Test cases:** T01: workspace relocation, occupied destination and escape attempts.
- **Risks:** OS case/path behavior differs; test current OS before claiming Windows support.
- **Exit criteria:** Containment and preservation checks pass.

## 1.3 — Configuration, catalogs and library contracts

Implemented under user authorization; see [Phase 1.3 report](phase-1-3-catalogs.md). Configuration and independent catalogs load through strict validators. Keyword sources/review revisions/approved packs are immutable; no real Master has been approved. Current suite: 48 discovered, 47 passed, 1 Windows junction test skipped. Phase 1.4 remains unstarted.

- **Objective:** Configuration, catalogs and library contracts.
- **Scope:** Independent category/subcategory/style/technique/motion IDs; versioned template/style/asset/keyword contracts, compatibility and draft/approved states. No actual Blender masters required.
- **Dependencies:** 1.2
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Validated schemas/config and initial catalog data; keyword input/review contract.
- **Acceptance criteria:** Cybersecurity is first review target; Tunnel/Wave share its pack. Pending terms cannot be offered as approved. Existing Gemini text stays unapproved.
- **Test cases:** T02, T17: add catalog entry without core change; incompatible combinations, unknown IDs, incomplete/pending keyword entries.
- **Risks:** Schema must not imply a listed template or style is executable; approval data cannot be fabricated.
- **Exit criteria:** Contracts load and validate; user source vs normalized draft vs approved Master remain distinct.

## 1.4 — Project, revision and presentation identities

Implemented under user authorization: [Phase 1.4 report](phase-1-4-projects.md). Pure immutable hierarchy and deterministic impact reports; no DB/persistence/state mutations. Suite: 74 discovered, 73 passed, 1 Windows junction test skipped. Phase 1.5 remains unstarted.

- **Objective:** Project, revision and presentation identities.
- **Scope:** Define project/collection/source links, reviewable revisions, one-shot MVP, presentation/aspect and output identities plus scope dependencies.
- **Dependencies:** 1.3
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Model contracts and synthetic fixtures for paths/artifact selections.
- **Acceptance criteria:** Category changes do not move files; variants have separate IDs; HD/4K share project exports; 9:16/1:1 and multi-shot remain later features.
- **Test cases:** T16: shared animation vs camera-only vs metadata-only impact with fixtures.
- **Risks:** Global scene hash alone cannot prove camera-only independence.
- **Exit criteria:** Deterministic impact rules and stable identity/path contracts approved.

## 1.5 — SQLite, artifacts and manifest projections

Implemented under user authorization; see [Phase 1.5 report](phase-1-5-repository.md). Explicit SQLite creation, transactional snapshot/artifact registration and recoverable manifest publication. Suite: 101 discovered, 100 passed, Windows junction test skipped. Phase 1.6 remains unstarted.

- **Objective:** SQLite, artifacts and manifest projections.
- **Scope:** Migration baseline, requests/projects, revisions, artifacts/selections, jobs/events and approvals needed for current features; complete future entities only when exercised.
- **Dependencies:** 1.4
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Repository/service layer, immutable artifact records and managed manifest projection.
- **Acceptance criteria:** SQLite is authoritative for state/selection; JSON version payloads are immutable; no media placeholders; project creation gate preserved.
- **Test cases:** T11: rollback, interruption before/after DB commit and manifest recovery; FK/schema-version checks.
- **Risks:** DB/filesystem commits are not atomic together; unknown files must remain preserved.
- **Exit criteria:** Crash reconciliation and history integrity pass with synthetic data.

## 1.6 — Stage gates and scoped invalidation

Implemented under explicit authorization; see [Phase 1.6 report](phase-1-6-workflow.md). Explicit backed-up schema-2 migration, bound decisions, atomic job claims and scoped revision reconciliation. Suite: 135 discovered, 134 passed, 1 Windows junction test skipped. Phase 1.7 remains unstarted.

- **Objective:** Stage gates and scoped invalidation.
- **Scope:** Consolidated-plan, reference, script, preview, budget and metadata gate contracts; job claims/waits/cancellation/recovery and hash-based stage keys.
- **Dependencies:** 1.5
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** State transition service, approval bindings, dependency impact records and job recovery logic.
- **Acceptance criteria:** Cannot advance without prerequisites; retain approvals for proven unaffected scopes; never fabricate approvals or reuse corrupt inputs.
- **Test cases:** T08, T11, T16: stale approvals, duplicate claims, resume/cancel and scope changes; frame inventory behavior with non-media fixtures only.
- **Risks:** Actual rendering/frame decode/bake behavior is deferred to production phases.
- **Exit criteria:** Foundation transitions/recovery pass without Blender or paid providers.

## 1.7 — Operator CLI and entry Skill

Implemented under explicit authorization; see [CLI/Skill report](phase-1-7-cli.md). Source launcher and guarded read-only/maintenance commands; no production executors. Suite: 149 discovered, 148 passed, 1 Windows junction test skipped. Bundled Skill validation requires unavailable PyYAML; restricted standard-library validation and route review completed without installing it. Phase 1.8 has now been implemented; see the final acceptance report.

- **Objective:** Operator CLI and entry Skill.
- **Scope:** Implement only foundation commands such as doctor, config validation, status/history and controlled foundation initialization; stock-video-studio routes through the same guards.
- **Dependencies:** 1.6
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Working foundation CLI and minimal studio Skill; no dummy render/generation commands.
- **Acceptance criteria:** Missing Blender/FFmpeg is reported as later-stage capability missing, not a Phase 1 failure or automatic install.
- **Test cases:** T03 foundation subset; calls from CLI/Skill enforce same guards; redacted errors.
- **Risks:** A Skill instruction cannot substitute for deterministic service guards.
- **Exit criteria:** Foundation commands usable and limitations explicit.

## 1.8 — Backup, Git exclusions and acceptance

Implemented under explicit authorization; see [backup/restore](phase-1-8-backup.md) and [acceptance](phase-1-acceptance.md). Full snapshot/restore tests use synthetic projects, artifacts and approval evidence. The actual checkout has no live production DB; its rehearsal uses explicit source-only mode. No Phase 2 work.

- **Objective:** Backup, Git exclusions and acceptance.
- **Scope:** Consistent SQLite snapshot, synthetic artifact manifest and restore rehearsal inside isolated workspace test area; review Git exclusions and future intake/binary handling.
- **Dependencies:** 1.7
- **Required skills:** stock-video-studio contract; skill-creator guidance when authoring its Skill in 1.7.
- **Deliverables:** Recovery evidence, Phase 1 acceptance report and updated documentation.
- **Acceptance criteria:** Restore matches hashes/history, no original overwritten, runtime/projects/credentials excluded from Git; recoverable project/runtime evidence included in backup with secrets omitted, LFS remains unconfigured until approved.
- **Test cases:** T13, T14 foundation subset; interrupted jobs and metadata approval evidence survive restore.
- **Risks:** Project caches and DB must be backed up coherently; workspace-only snapshots are not offsite protection.
- **Exit criteria:** All Phase 1 tests pass; no production media or deferred features presented as complete.

## Boundary and handoff

Phase 1 tests with small synthetic non-production data within the workspace. Version contracts for Eevee/Cycles, multi-shot, additional aspects and simulation are not implementations of those capabilities. Do not write .blend placeholders, run generation, contact paid APIs, create upload adapters or seed unapproved Master keywords as active.

Actual source inspection occurs before Phase 3: the user supplies the existing Tunnel .blend plus textures/linked libraries; copy intake preserves originals and source layout. Record Blender/build, dependency paths, rights, parameters, compatibility and test evidence before registering an immutable master. Missing assets may block Phase 3 but not Phase 1.

After Phase 1, Phase 2 handles concepts/reference and Master review; Phases 3–4 prove the template Tunnel, start–end Object Reveal and new procedural route. The latter two stop at reviewed Preview. Phases 5–6 complete Tunnel 4K/HD, history and approved generic metadata/local preparation. Actual platform readiness requires a separately selected platform and current checks; no default target is implied by the Adobe keyword rule.
