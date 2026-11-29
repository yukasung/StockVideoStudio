# Phase 2 — concepts and verified references

Implemented under explicit user authorization, 2026-11-29 (Asia/Bangkok). The user selected **capability-only acceptance using fixtures; the actual production reference remains waiting**. No real reference generation, provider calls, dependency installs, Blender inspection, scene construction, Phase 3 or Git commit/push is authorized by this delivery.

## Boundaries and storage

Three project Skills now exist: stock-video-studio remains the operation entry point; stock-video-director proposes concepts and comparison evidence; stock-video-reference-designer prepares prompt/analysis handoffs. Python owns deterministic storage, decoding, hashes and gates. Specialists cannot approve their own work or claim jobs. The remaining six production Skills/executors stay deferred.

Concepts exist before project allocation. Their immutable JSON, similarity reports, copied prompt recipes, prompts, source image attempts, provenance/validation packets and analyses live under runtime/intake/<request-uuid>/. Each attempt has a new UUID filename. No project/master/scene is copied merely by proposing or verifying a reference. Partial writes survive transaction failures, remain unregistered and cannot silently become selected evidence; retry uses a new identity. There is no cleanup command.

SQLite schema 3 adds concepts, globally unique exact reservations, concept decisions, prompt requests, reference candidates, analyses, human reviews, selected references, registered intake files and pre-project events. Payload/audit rows are immutable; only selected-reference pointers change transactionally with a new immutable review. Request state is derived from current concept, evidence and decisions. Read-only packet/state APIs use a consistent deferred SQLite read transaction.

## Explicit migration

Opening a database never creates or upgrades it. Phase 2 requires schema 3; a schema-2 foundation database can be migrated only with stopped workers/external writers:

```text
python -B scripts/studio.py intake migrate --quiesced
```

Use the existing pinned Python 3.12.15, without installing anything. Missing DB is an error. If an operator separately authorizes initialization, existing `init --workflow --quiesced` creates the absent schema-2 database, followed by the explicit intake migration above. This delivery does not initialize the actual checkout's DB.

Migration first creates/verifies a complete Phase 1.8 backup of schema 2, rejects running/cancellation-pending workers, then applies schema-3 DDL/checksum atomically. Failure retains backup/attempt files and rolls back DDL. Repository/Workflow preserve schema-1/2 backward compatibility; new Phase 2 intake and future Blender executors require schema 3. Historical foundation approval rows alone do not certify a Phase 2 reference.

## Concept proposal and novelty

```text
python -B scripts/studio.py request create --label "A proposed animation"
python -B scripts/studio.py concept propose <request-uuid> --file <relative-concept-json>
python -B scripts/studio.py request show <request-uuid>
python -B scripts/studio.py request history <request-uuid> --limit 20
```

Concept JSON schema 1 requires:

```json
{
  "schema_version": 1,
  "summary": "A concise original visual concept",
  "seed": 42,
  "ai_assisted": true,
  "category_id": "cybersecurity",
  "subcategory_id": null,
  "style_ids": [],
  "technique_ids": [],
  "motion_ids": ["tunnel-loop"],
  "visual": {
    "subject": "Describe the intended focal elements",
    "composition": "Describe viewpoint and spatial arrangement",
    "palette": "Describe colors and contrast",
    "motion": "Describe the motion pattern",
    "geometry": "Describe practical reusable forms",
    "materials": "Describe material treatment",
    "lighting": "Describe manageable Eevee lighting"
  },
  "clip_kind": "loop",
  "loop_strategy": "Explain the periodic strategy or start-end behavior",
  "route": "template",
  "novelty_rationale": "Explain material differences and limits of the comparison"
}
```

This is a schema illustration, not an approved production concept. Other supported clip kind: start-end. Proposed routes: template, procedural, new-script; none executes production or authorizes script writing. Seed is an integer from 0 through 2^63−1. Independent catalog IDs and parent/subcategory relations are validated; retired IDs are rejected. Draft IDs may describe plans but do not activate techniques, templates or Keyword Masters. Resolved catalog snapshot/hash is frozen into the proposal.

Normalized NFKC/case-folded summary text and all seven visual descriptors receive separate unique keys. Changing the seed or wording alone cannot evade an exact descriptor reservation. Reservations persist across requests, superseded proposals and restart. SQLite uniqueness plus serialized transaction/workspace writes protect simultaneous proposals. Rejected proposals do not erase history or free their exact signature.

Structured-v1 compares composition, palette and motion token Jaccard overlap against all stored concepts. The weighted score uses .45/.25/.30 respectively; scores >= .65 flag likely similarity. Reports freeze candidate IDs, component scores, method, threshold and limits. This is a deterministic triage heuristic, not image similarity, an external stock-catalog search or legal originality proof. Distinct proposals can proceed with the report; likely matches require a bound human decision before saving a prompt:

```text
python -B scripts/studio.py concept binding <concept-uuid>
python -B scripts/studio.py concept review <concept-uuid> --decision proceed --actor <alias> --reason <review-reason> --binding <shown-hash>
```

Rejected concepts remain blocked. New concepts within a request supersede older versions; old prompts/references cannot satisfy the current concept. After project registration, use the project revision workflow instead of replacing its intake concept.

Variants use a separate request plus `concept propose ... --source-concept <verified-current-source> --changes <change-text> ...` and, when applicable, `--major-composition`. Every variant change list requires human concept review. Minor variants may import/copy the selected verified source image with fresh reference confirmation. A major composition change cannot reuse the same normalized source pixels. Once imported, the variant owns immutable copied evidence; no source-project approval is inherited.

## Prompt and provider handoff

```text
python -B scripts/studio.py reference prompt <concept-uuid>
```

prompts/reference-eevee-v001.txt is a tracked, versioned recipe. Every prompt saves its exact recipe copy/hash and embeds the complete bound concept as data. It requests one standalone 16:9 single-scene candidate, practical Eevee construction, no baked simulation/collage/logos/watermarks/unwanted text. Still-image evidence cannot prove motion or seamless looping.

Optional `--provider <relative-json>` accepts only `{ "kind": "manual", "name": "operator", "version": "v001", "available": true }` with kinds none/manual/interactive/api/comfyui. Count is fixed at one. Manual/available-interactive contracts describe a handoff; unavailable/none and API/ComfyUI contracts remain waiting_input. No network adapter, endpoint/credential configuration, execution callback, automatic generation or paid fallback is implemented. An available flag is not evidence a provider ran. A separately authorized interactive generation may reuse an installed imagegen capability, then explicitly import its actual output; it is not invoked during capability tests.

No provider/image leaves the persisted request awaiting_reference across restart. Prompts are not dummy images or success records.

## Read-only source import and deterministic image checks

```text
python -B scripts/studio.py reference import <prompt-uuid> --source <workspace-relative-png> --provenance <relative-json>
```

External originals require an absolute path plus explicit `--allow-external-source`. Regular files only, with symlink/junction/ancestor escape checks and no source edits. Reads are bounded to 32 MiB; no external URL download or source migration occurs. Corrupt/unsupported bounded inputs are retained under a unique attempt name with failed technical properties, not selected as valid references.

The standard-library decoder supports non-interlaced 8-bit truecolor RGB/RGBA PNG, minimum 320×180, maximum 4096 per dimension, aspect within .02 of 16:9. It checks signature, chunk CRC/type/order, IHDR, consecutive IDAT, IEND, zlib stream/decoded length and all five row filters. Animated PNG, palette/grayscale/16-bit/interlaced PNG, tRNS normalization, JPEG and other formats are explicitly unsupported. They require a separately authorized conversion/capability; changing the extension is not conversion. Chunk/filter behavior was checked against the [W3C PNG specification](https://www.w3.org/TR/png-3/); these size/format restrictions are local MVP policy.

The source file SHA and a dimension-bound canonical RGBA sample hash are retained separately. RGB and opaque RGBA representations can share the same pixel hash. This is exact sample matching, not perceptual/color-managed similarity. Identical pixels already used by another concept are blocked except for the explicit minor-variant source-copy route. Failed imports can be rejected or replaced through a new attempt, preserving originals.

Provenance JSON requires source_kind (manual/interactive/api/comfyui), creator, source_locator, rights_status (confirmed/unresolved), rights_evidence, ai_generated (boolean), provider, model and generation_id. Text values must be nonempty; use explicit descriptive values such as not-applicable rather than inventing IDs. Do not put credentials in records. Provenance is copied into a hash-registered human-readable reference packet. Technical decoding, supplied rights assertions and human rights review are separate; no platform eligibility/disclosure decision is inferred from ai_generated.

## Analysis and exact human confirmation

```text
python -B scripts/studio.py reference inspect <candidate-uuid>
python -B scripts/studio.py reference analyze <candidate-uuid> --file <relative-analysis-json>
python -B scripts/studio.py reference binding <candidate-uuid>
python -B scripts/studio.py reference review <candidate-uuid> --decision approved --actor <human-alias> --reason <review-reason> --binding <shown-hash>
```

Inspect returns paths/hashes for the actual image, concept, prompt, provenance/validation packet and latest analysis, plus technical properties, rights state and current binding. Open these artifacts and inspect the actual image before approval. Human visual inspection is required; technical PNG decoding does not detect collage, logos, unwanted text, practical geometry or ownership.

Analysis JSON requires nonempty text fields: camera, composition, geometry_budget, materials_lights, animated_elements, motion_path, periodic_strategy, expected_deviations, originality, concept_relation. It also requires explicit boolean flags: standalone, no_unwanted_text, no_logos_watermarks, concept_match, eevee_feasible, rights_resolved. Unknown/failed visual judgments remain false. A successful analysis is not approval.

Approval requires deterministic image checks, confirmed provenance rights, complete analysis with all flags true and an exact current binding. The binding covers concept/similarity evidence, prompt identity, image bytes, technical/provenance/lineage data and latest analysis. Any relevant file/hash change or new analysis invalidates the prior confirmation. Rejection works even before analysis; the latest rejection blocks the selected reference. A new candidate does not automatically replace a still-valid selected one; selection changes only with a fresh approved review. There is one selected candidate per concept.

These commands record explicit trusted-local human decisions; actor aliases are not authentication. A validator/Skill must not invoke approval merely because implementation was authorized. False factual/technical findings cannot be waived as artistic exceptions.

With a confirmed current reference, status becomes reference_verified. The service exposes verified concept/reference bindings for later consolidated-plan/project registration. It still reports production_allowed=false because this phase does not implement plan authoring/scene execution. On schema 3, Repository.register_project rejects unverified/mismatched intake even when caller-created foundation approvals exist; scene job input checks revalidate the selected reference before claim. Actual Blender executors must retain these guards in Phase 3. Missing/invalid/rejected references remain awaiting_reference or awaiting_reference_review, never implicit project/master copies.

## Recovery and acceptance

Phase 1.8 backup/restore now understands schema 3 and includes every registered intake file plus immutable request/review events. Snapshot verification checks intake hashes/lengths; recovery preserves awaiting_reference and reference_verified states without calling providers, claiming jobs or recreating human decisions. Existing schema-1/2 recovery remains supported.

See [Phase 2 acceptance](phase-2-acceptance.md) for executed tests, platform limits and the capability-only stop point. Actual Cybersecurity Concept/Reference production remains pending separate instructions; Blender/template inspection and Phase 3 remain unstarted.
