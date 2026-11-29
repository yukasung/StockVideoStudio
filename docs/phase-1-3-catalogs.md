# Phase 1.3 — configuration, catalogs and Keyword review

Implemented 2026-11-29 under explicit authorization. Standard library only, no installation or Phase 1.4 project-identity implementation. No production Masters have been approved by this implementation task. No commit/push performed.

## Configuration API

`configuration.load_config(workspace, settings=None, local=None, overrides=None)` loads config/defaults.json followed by explicitly supplied workspace settings, ignored local settings and explicit overrides. Optional files are not guessed: no argument means no file read; an explicitly requested missing file is an error. Defaults are never rewritten. Overrides are merged into independent in-memory values; each source is recorded with a SHA-256 (explicit overrides are canonically serialized for hashing). Input source order is retained for audit.

Strict schema version 1: pinned python_version=3.12.15; timezone UTC or Asia/Bangkok; render engine=eevee, workers=1, aspect=16:9, simulation=false. These are active initial capabilities, not implementation of other engines/aspects/simulation. Timezone IDs are validated without an external tzdata dependency on Windows. Executables accepts only blender/ffmpeg/ffprobe string paths; values are not executed or required to exist here. Artifact containment is still handled by Workspace. Machine-specific executable overrides belong in ignored config/local.json, not portable defaults. No local config is created automatically.

Unknown fields, invalid types (including bool in integer fields), unsupported schema versions, duplicate JSON keys, NaN/Infinity and malformed UTF-8/JSON fail. Errors describe contract failures without echoing configuration values. Secret values are unsupported; no environment dump or API credential configuration is introduced. This is an explicit validator for supported contracts, not a full JSON Schema implementation.

## Catalogs and reusable definitions

`Catalog.load(workspace, relative='catalog/catalog-v001.json')` loads an explicitly selected immutable version. `get(dimension, id, approved=False)` resolves known IDs and optionally requires approved status. Independent dimensions: categories, subcategories, styles, techniques, motions. IDs use lowercase ASCII slugs. Subcategories require an existing category parent. Entries have draft/approved/retired states; duplicates, unknown dimensions/IDs, unknown fields and missing parents fail.

The initial catalog contains 19 planned categories, 10 planned animation/motion IDs, Abstract style, Keyframes and Geometry Nodes technique IDs. All are draft catalog entries, not production-ready templates or approved keyword packs. Motion IDs retain the existing catalog slugs tunnel-loop/wave-loop; their keyword packs are shared across categories. Changing catalog classification does not rename project directories. Add data to a new catalog version to extend categories without core-code edits. Actual library approval/keyword approval and catalog classification approval are distinct.

`validate_library(definition, catalog)` checks template/style/asset definition shape: stable ID/version/status, engines, techniques, dependencies, parameter type/description, provenance, test-evidence references and optional artifact path/hash. Approved definitions require artifact/test evidence fields. `compatible(definitions, catalog, engine=..., techniques=...)` checks approved states, exact dependency closure, conflicting versions/cycles and supported engine/techniques. Every supplied definition must declare support for all selected techniques; there is no implicit wildcard.

These are definition contracts only: an approved-looking input object/test-description string does not certify a Blender file. No actual reusable definitions are seeded as approved, no binary is read/rendered, and no template-master approval workflow is implemented. Actual artifact hash/rights/build/render verification is required in the later asset/template registration phase. Production readiness must never be inferred solely from `compatible(...) == True`.

## Source and immutable keyword version API

Use `KeywordLibrary(workspace, catalog)`:

1. `preserve_source(source_id, raw_bytes, label=..., dimension=..., scope_id=...)` stores original bytes unchanged under catalog/keywords/sources/<id>/original.txt, with source.json containing source scope, label, SHA-256 and UTC submission time. Existing source identity is refused. Source reads verify original hash.
2. `create_draft(draft_id, dimension=..., scope_id=..., source_ids=[...], terms=[...], changes_th=...)` writes drafts/<id>/v001.json as normalized_draft. Spelling/meaning edits are explicit proposed data with Thai change rationale, not an automatic spelling oracle. Duplicate words/aliases must be resolved in the proposed normalization, never silently dropped from original input. Incomplete term details may remain in a draft.
3. `advance(path, status=...)` writes the next absent revision. Allowed transitions: normalized_draft → normalized_draft or review_required; review_required → returned_for_revision; returned_for_revision → normalized_draft. Editing terms requires a normalized revision. Returned reviews require reviewer/reason. Review-required terms must all have complete definitions. Every new revision records the preceding exact path/hash and keeps scope/source lineage stable.
4. `review_digest(path)` supplies the exact bytes hash to show with the review. `approve(path, pack_version='v001', selected_ids=[...], reviewer=..., confirmed_digest=...)` requires review_required state, nonempty valid selection, reviewer identity and the matching review hash. It writes only selected terms into a new approved pack at keywords/<dimension>/<scope>/v001.json. Other terms stay in the preserved review; partial approval never makes the remainder active.
5. `approved_pack(dimension, scope_id, version)` requires an exact version, revalidates term completeness, source/review evidence, selection and pack payload. No latest-version fallback. New versions never rewrite old packs. `candidates(references)` loads only these approved versions, combines Category/Motion/etc., deduplicates canonical/explicit synonym overlap and retains every contributing term's conditions/provenance. Ambiguous synonym bridges across multiple candidates fail for manual resolution.

Each term has id, canonical English word/phrase, meaning_th, use_when, avoid_when, evidence_required, synonyms and optional examples (empty list allowed). Thai meaning and nonempty condition/prohibition/evidence lists are mandatory before review. English comma-free keywords/phrases prevent contaminating later comma-separated exports. Related concepts are not automatically merged. Canonical/alias matching normalizes case, whitespace and NFC; unlisted spelling variants are not assumed equivalent.

Candidate results always require_video_review=true. No render/video analysis, project keyword export, Title/Description generation, automatic ranking, per-job approval/promotion, metadata impact report or project mutation is implemented in Phase 1.3. Those remain later workflow stages. Approving a reusable pack is never approval for a final video.

## Review trust and failure handling

This is a trusted local service API, not a human-authentication UI or cryptographic signature system. A caller must obtain real human confirmation before invoking approve; tests use synthetic reviewer identities in isolated fixture workspaces only. Changes to original sources, reviewed draft parents or approved term payloads are detected by provenance checks. This does not defend against an attacker rewriting all files and all hashes consistently. Approval UI/audit integration is deferred to later phases.

All writes use Phase 1.2 Workspace exclusive creation and protection checks. Multi-file source import is guarded by the workspace writer lock but is not a DB transaction: a failed attempt may leave a preserved incomplete source folder. No successful source is returned unless all files were written; later source reads must validate metadata/hash. Do not overwrite/retry such a source ID or delete evidence automatically. Use a new identity after review. Draft/pack failures similarly preserve files and never auto-upgrade status. Retired/rejected/future impact-review contracts remain documented; there is no silent automatic update of previous metadata.

## Seeds and user material

catalog/keywords/seed-v001.json contains small system-proposed candidate vocabularies for all 19 categories plus Tunnel/Wave motion examples. It is draft input only, with incomplete detailed term conditions intentionally awaiting human review. `load_keyword_seed` validates references and draft status; `candidates` never reads seed vocabulary. No approved pack directories/files are created in the real workspace.

Cybersecurity is first review target. The user's Gemini original is preserved in docs/keyword-source-gemini.md; it has not been imported into active packs. Neither the initial assistant 16-term list nor the seed words are user-approved Masters or verified popularity data. Approving implementation does not approve vocabulary. Future source ingestion/normalization must retain the supplied original and explicit human-confirmed corrections.

## Verification and handoff

Run pinned Python with `-B -m unittest discover -s tests -v` (see [setup](setup.md)). Observed macOS arm64/CPython 3.12.15: **48 discovered, 47 passed, 1 Windows-only junction test skipped**. Includes 24 new configuration/catalog/keyword tests plus prior setup/workspace coverage. Fixtures retained under ignored runtime/catalog-tests/; no dependency installed or runtime production DB created.

T02: category additions through new JSON version, strict IDs/types/references, configuration precedence and provenance. T17 foundation subset: source preservation, normalized revisions/return/review, completeness gates, partial approval, digest mismatch, pack/source tampering, immutable version loading, Category/Motion composition, pending seed exclusion, unknown refs and synonym collisions. Structural template/style/asset compatibility covers engine/technique/dependency mismatch and cycles. Windows/Linux actual execution remains pending; no unsupported cross-platform success claim.

Phase 1.3 is ready for review. Phase 1.4 project/revision/presentation identities, SQLite and state engines are unstarted. Production template inspection remains deferred before Phase 3. Future implementation must use exact approved library versions and separately review video relevance.
