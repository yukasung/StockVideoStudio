# Phase 2 capability-only acceptance

2026-11-29 (Asia/Bangkok), current macOS arm64 checkout. The user explicitly selected: **test the system with fixtures; keep the actual Reference waiting**. This satisfies the plan's capability-only exit option. It does not certify an actual Cybersecurity concept/reference, production license, visual result or Blender scene. Phase 3 remains unstarted.

## Implemented scope

- Immutable concept proposals with seeds, explicit AI assistance, independent catalog dimensions and frozen catalog snapshots. Exact normalized text/descriptor reservations and persisted structured similarity evidence, with explicit human review for likely matches and variant changes.
- Versioned practical Eevee prompt recipe and saved per-attempt copies/hashes. One-image provider handoff contract; absent providers persist awaiting_reference. API/ComfyUI contracts do not execute integrations or paid fallbacks.
- Bounded read-only source import and standard-library PNG decoding, source/pixel hashes, retained failed attempts and provenance/AI/rights records. External reads require explicit authorization; links/path escapes are rejected.
- Structured reference analysis and current hash-bound human approval/rejection, single selected reference, stale-content/analysis invalidation and explicit minor/major variant handling.
- Explicit backed-up schema-2→3 migration, shared CLI/services, pre-project audit history and schema-3 backup/restore. Existing project-registration/scene-input guards recheck verified intake instead of trusting foundation approval rows alone.
- Primary stock-video-studio Skill updated; stock-video-director and stock-video-reference-designer added as proposal/evidence specialists. No independent queue/approval authority.

## Verification

Existing Python **3.12.15**, standard library only. Full suite: **205 discovered; 204 passed; 1 Windows-only junction case skipped**. Phase 2 adds **27 cases** (23 service/decoder/integration tests and 4 CLI tests) to the prior 178-case baseline.

```text
python -B -m unittest discover -s tests -q
```

| Acceptance area | Observed evidence |
| --- | --- |
| T04 / R05 | Exact seed/text/descriptor collisions rejected; normalized case/Unicode variants cannot evade text reservation; likely similarity blocks prompt until exact review; materially distinct descriptors proceed; independent concurrent DB connections reserve only one concept |
| T05 / R06–R07 | Prompt survives provider absence/reopen; corrupt/non-PNG/CRC/truncation/wrong-aspect/APNG/decoded-overflow inputs fail; RGB/RGBA and all five PNG filter paths produce expected canonical sample hashes; no automatic conversion/provider execution |
| Rights and visual review | Unresolved provenance and each failed visual/feasibility flag block confirmation; complete analysis alone does not approve; rejection before analysis and after selection remains blocking; new selection is explicit |
| T08 reference subset / R12 | Stale binding/new analysis/modified copied image/changed recipe/superseded concept cannot satisfy reference gate; exact approved packet permits a guarded handoff but creates no scene/master copy |
| Variant contract | Verified-source minor variant needs an explicit change review and fresh reference approval; major composition change cannot reuse the source pixels |
| Containment/no-overwrite | External original unchanged after authorized copy; unauthorized external read, links and traversal rejected; interrupted file/DB commit preserves partial source copies; retry uses unique names |
| Existing service guards | Caller-created text-reference foundation approvals cannot register a schema-3 project; mismatched verified concept/reference evidence rejected; stale reference blocks queued scene input validation |
| Recovery | Failed migration rolls back DDL and retains a verified schema-2 snapshot; schema-3 backup/restore preserves both awaiting_reference and reference_verified states, exact bindings and pre-project event counts; no provider/job auto-resume |
| Operator surface | CLI request→concept→prompt→waiting→import→inspect→analysis→exact human review round trip works in an isolated fixture; missing DB is not initialized implicitly; safe errors omit raw input values; read-only show does not create files |

Fixtures explicitly identify their synthetic pixels, test-only rights assertions and synthetic human actor. They are not placed in production projects or registered as Masters. Test databases, source copies, backups, failed attempts and restored workspaces stay in ignored runtime/ directories and are retained. A fixture verifies the foundation registration/job-request handoff only; no Blender scene, real render or production executor is created/executed.

Entry/new Skill frontmatter and all local document links were checked with the standard library, along with CLI routes. The bundled general Skill validator requires unavailable PyYAML; it remains unexecuted without installing that dependency. This is restricted validation, not full YAML-tool certification. Source whitespace/Git exclusion checks pass. The actual root runtime/studio.sqlite3 remains absent; doctor continues to distinguish foundation readiness from production readiness.

## Limitations and handoff

The PNG decoder is a documented restricted subset, not a general image toolkit: JPEG, grayscale/palette/interlaced/16-bit PNG and other formats need separately authorized conversion or later decoder capability. Pixel hashing matches decoded sample bytes/dimensions, without perceptual matching/color management. It cannot determine collage/logos/watermarks/visual quality/ownership; competent image inspection and human confirmation remain necessary. Descriptor similarity is a local heuristic, not proof of novelty, a stock-market search or legal clearance.

Review actor aliases and rights flags are trusted local operator evidence, not authentication or automated rights verification. No API/ComfyUI network executor, image generation, cost-bearing provider, interactive imagegen run or platform eligibility/disclosure check occurred. Actual source Blender inspection remains deferred before Phase 3. Keyword seeds/Masters have not been approved or activated by capability tests.

Existing schema-1/2 data remains readable. After migration to schema 3, scene gates require actual intake verification; legacy projects without it fail closed. Automatic adoption/rebinding of existing projects is not implemented or authorized; preserve their backup/history and plan any such migration separately. New pre-project requests are the supported Phase 2 path. No files/history are rewritten to fabricate verification.

Executed evidence is macOS arm64 only; Windows/Linux and the skipped Windows junction case require actual host runs. Local backups share the source disk and do not establish offsite disaster recovery. No new dependency/tool installation, live DB migration, production image/master/scene changes, Phase 3, Git commit or push was performed.

The system is ready for capability-only review. When separately requested, the next permitted production action is proposing the actual Cybersecurity concept and collecting/reviewing its real reference through these gates. Phase 3 requires its own authorization and that actual verified reference, plus compatible Blender and supplied template assets.

## Subsequent authorized work

Phase 3 Template/Scene service development was later explicitly requested. Its [readiness report](phase-3-readiness.md) keeps actual Blender/Tunnel acceptance blocked; this Phase 2 report retains the capability-only baseline and does not supply a real production reference.
