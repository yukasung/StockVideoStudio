# Phase 1.4 — project hierarchy and impact contracts

Implemented under explicit user authorization, 2026-11-29. Pure standard-library models and comparison functions only. No dependency installed, production directory/media created, SQLite/persistence/state engine or Phase 1.5 started. No commit/push performed.

## Immutable records

`src/stock_video_studio/projects.py` defines frozen, slotted dataclasses. Constructors validate their scalar fields; ProjectSnapshot validates relationships. Project/revision/shot/presentation/output IDs are canonical UUID strings. Catalog IDs remain lowercase slugs. Tuple collections and frozen child records prevent nested in-place mutation. `to_dict()` creates an independent payload; `ProjectSnapshot.from_dict()` strictly validates a complete schema-version-1 JSON shape (including unknown fields, type checks and relationships). Use configuration.encode_json/decode_json for serialization; there is no disk writer or DB repository in this phase.

| Record | Identity and fields |
| --- | --- |
| Project | UUID, stable descriptive slug, UTC creation timestamp, workspace timezone/creation month, category/subcategory, independent style/technique/motion ID tuples, collection UUIDs, optional source project/revision pair |
| Revision | UUID/project ID, sequential number/label r001, parent ID, shared-input digest, whole-scene digest, common metadata digest, optional scope-evidence digest |
| Shot | UUID/revision ID, loop or start_end, frame count, exact rational FPS and shot-scope digest; duration calculated as Fraction, not rounded floating point |
| Presentation | UUID/shot ID, aspect, camera ID/hash, render settings hash, native render dimensions and optional aspect-specific metadata hash |
| Output | UUID/presentation ID, delivery dimensions, codec identifier, profile digest and mp4/mov container |

`Project.new(...)` allocates a fresh UUID in memory, not a production directory. For variants supply both source project/revision IDs; it rejects self-parenting. Source existence and cross-project lineage resolution require the later repository. Collections have stable UUIDs but no registry or project lookup is implemented yet.

Creation month is derived from UTC timestamp in UTC or Asia/Bangkok (+07:00) without requiring Windows tzdata. Changing category/collection does not affect `projects/<YYYYMM>/<uuid>-<slug>/`. Project ID/slug/creation/source fields are immutable across comparisons; a new animation is a new project, not a replacement path. Snapshot constructors can represent a supplied old record, but repository-level historical uniqueness/creation gates belong to later phases.

Hierarchy validation checks duplicate IDs, revision/project and shot/revision links, presentation/shot and output/presentation references, missing child collections, duplicate shot/aspect combinations and duplicate delivery profiles. Each shot has at least one presentation and each presentation at least one output. Category/subcategory consistency and known style/technique/motion references are checked explicitly via `snapshot.validate_catalog(catalog)`; catalog draft status is not certification for production.

## Paths and native resolution

`snapshot.output_path(output_id)` computes a workspace-relative path only. All resolutions/aspects are siblings in exports/ and use slug, revision label, aspect, dimensions and full output ID. Container determines extension. Title never affects filenames. HD/4K output records can share a presentation/native frame source. Output dimensions must have the presentation's aspect and cannot exceed its declared native render dimensions: requesting higher native resolution requires changing presentation render inputs first.

Declared dimensions/profile digests are contracts, not verified .blend settings or decoded video properties. No codec compatibility, encoding, loop validity, frame reuse or asset rights are certified here. Actual source artifacts and output properties require later validation.

Models admit one or multiple shots and 16:9/9:16/1:1 to establish future identity contracts. `validate_initial_capabilities()` separately enforces one-shot 16:9 for the first production route. Modeling/testing a future aspect or multiple shots does not enable their production/render workflow.

## Pure impact comparison

`src/stock_video_studio/impact.py`: `compare_snapshots(before, after, scopes_verified=False)` compares the same animation's adjacent revisions without mutating files, records or approvals. Exact unchanged snapshots yield no work. Changed snapshots require a new UUID, parent equal to the prior revision and number incremented by one; immutable project identity must match.

| Change | Required re-evaluation |
| --- | --- |
| Shared animation/material/dependency digest; selected style/technique/motion IDs | All presentations' frames, previews, visual checks, downstream outputs/metadata and associated approval requirements |
| Whole .blend digest differs, scope independence unproven | Conservatively all presentations, even if shared/camera fingerprints claim no changes |
| Verified camera/render settings/native size change | Only that presentation's frames, Preview, visual checks, outputs, estimate and metadata |
| Shot timing/clip kind/scope change | Presentations of that shot only |
| Codec/container/output profile or deliverable size within native capacity | That output's encoding, technical metadata, delivery validation/package and affected render-budget review; retain frames, Preview and text approval |
| Common text/category/subcategory change | Metadata review and associated packages; no render/encode/Preview invalidation |
| Aspect-specific text change | Only that presentation's metadata/package; no render |
| Added/removed presentation | Its artifacts plus common metadata intersection review across previous/new delivery scope |

The frozen ImpactReport lists reasons, affected frame/Preview/visual-validation presentation IDs, encode/delivery-validation output IDs, textual/technical metadata scopes, Preview/budget/text-approval scopes, package output scopes and preserved frame/output scopes. Removed records remain in the affected-ID union so later repositories can invalidate their old selections without deleting files. Results are deterministically sorted IDs, not chosen keyword order.

`preserved_presentations` means frame/visual work unaffected, not that every metadata/package approval for that presentation remains valid. `metadata_approvals` covers text; `package_outputs` covers bindings/technical changes too. A resolution/codec change therefore does not unnecessarily discard text approval, but the changed file/package still needs checking. No new human approval is created, transferred or silently invalidated in storage; these lists are requirements for the later state/approval service.

## Scope evidence boundary

Camera-only preservation after a .blend change requires `scopes_verified=True`, nonempty scope-evidence hashes in both revisions and a changed evidence-manifest hash. The caller must have independently validated those manifests against real scene dependencies. Passing a boolean/digest is not proof by itself: this phase does not parse Blender or certify scope extraction. If evidence is missing/unchanged/unverified, comparison conservatively invalidates all frame scopes. Changed explicit shot/camera fingerprints also invalidate their scopes even if the whole-scene digest is unchanged.

Shared fingerprints must include all shared animation, materials, lights, selected components/versions and relevant render/toolchain inputs. Presentation fingerprints include camera and aspect-render inputs. Output profile fingerprints cover encoding/color policy. Immutable artifact hashes, state binding and dependency extraction are later phases; a checksum alone never grants permission to reuse frames or render.

## Tests and exit

Run pinned Python with `-B -m unittest discover -s tests -v` per [setup](setup.md). On macOS arm64/CPython 3.12.15: **74 discovered, 73 passed, 1 Windows junction test skipped**. Includes 26 new pure hierarchy/impact tests and all previous 48 cases. New model tests create no production files; existing setup/workspace/catalog tests retain isolated fixtures under ignored runtime/.

Coverage: timezone month boundary, category-independent path, variant source links/new identity, immutable JSON roundtrip, unknown fields/schema types, invalid IDs/timestamps/hashes/timing, exact fractional duration, broken parent/child references, duplicate IDs/profiles, aspect/native-size checks, shared exports and container paths, initial capability gate and catalog refs. Impact tests include unchanged data, shared changes, conservative whole-scene handling, camera-only verified scopes, common/aspect text, codec-only technical updates, reclassification, added/removed aspects, changed timing, multiple-shot isolation and invalid revision lineage.

Phase 1.4 is ready for review with deterministic contracts and rules. Windows/Linux actual execution and real Blender scope evidence remain unverified. Stop before Phase 1.5: no SQL schema, production DB, artifact selection repository, filesystem manifest writer, render queue or approval-state mutations have been added.
