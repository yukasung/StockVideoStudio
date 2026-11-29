# Metadata and Master Keyword contracts

Accepted planning decisions, 2026-11-29. Phase 1.3 now provides configuration/catalog/keyword-review code and unapproved JSON seeds; see [implementation contract](phase-1-3-catalogs.md). Phase 6 now implements grounded metadata, exact review, overview and preparation services; see [implementation](phase-6-metadata-preparation.md). No approved actual production Master or video metadata exists yet. See [interview decisions](interview-decisions.md) for the complete interview and [data model](data-model.md) for persistence.

## Library layout and ownership

Proposed paths (create only when actually used):

```text
catalog/keywords/
  sources/<source-id>/original.txt
  drafts/<draft-id>/v001.json
  categories/cybersecurity/v001.json
  subcategories/<id>/v001.json
  motions/tunnel/v001.json
  motions/wave/v001.json
  styles/<id>/v001.json
  techniques/<id>/v001.json
```

One category pack is shared by all relevant motions. Never duplicate Cybersecurity wholesale into Tunnel and Wave packs. Entries have stable term IDs; packs reference entries or define their owner once, with cross-pack references rather than conflicting copies. Category/style/technique/motion are independent catalogs. Resolve exact approved versions and record them on each metadata draft.

Original submissions are immutable: source ID, supplied text/attachment hash, source label, submitted time and related category/motion. Normalization creates a separate draft with spelling changes, duplicate/synonym decisions, proposed placement and Thai reasons. Terms include canonical English spelling/phrase, Thai meaning, use conditions, prohibitions, required evidence, synonym IDs, optional ambiguity examples, review status and provenance. Do not merge merely related terms such as authentication and authorization.

Review lifecycle: submitted → normalized_draft → review_required → approved (per selected term/pack version), or returned_for_revision. A new version never overwrites old approved packs. Approval requires complete term conditions and provenance; partial batch approval includes only approved terms in an active pack. Retired/rejected/pending terms remain traceable but unavailable for automatic suggestion. Approved means eligible for consideration, not mandatory inclusion.

Seed all planned categories as drafts; fully review Cybersecurity first. No prerequisite to finish all 19 categories before MVP. User-provided Master lists take precedence as source input, but only the organized version explicitly confirmed by the user becomes approved. Job-only terms can be approved for a video independently; promotion into a reusable pack requires separate complete review. Reusable preferences learned from edits also require explicit approval with category/style scope.

A library change produces an impact report, not silent edits to approved projects. Preserve original metadata/library versions. Confirm corrections per project; block metadata export if a known false factual claim remains. Library changes alone do not trigger re-rendering.

## Grounding and review

Inspect the full final rendered clip, representative frames and measured technical properties. If tools cannot inspect a temporal/visual detail, explicitly request human verification of that detail; do not claim full inspection from sampled stills. Reference images, project names and concept prompts cannot replace final-video evidence.

Propose two short English title phrases: visual and conceptual, with Thai rationale. Description is 1–2 natural English sentences describing visible content/motion and supported concepts; no hype or keyword stuffing. Keep resolution/FPS in technical properties. Statements of encryption/security are conceptual depictions, not assertions of real functional security. Seamless loop and production technique claims require applicable validation/production evidence.

Keywords include visible subjects and supported concepts; words and meaningful phrases are allowed. Use specific distinguishing terms first, broad terms only when adding real context. Deduplicate aliases without losing distinct meanings. Do not infer popularity/search volume from unsupported claims. Provide primary and supplementary candidates, evidence/reasons (especially ambiguous concepts and top ranks), and user-selected ordered export terms. Primary is the initial proposal; supplementary terms enter export only by user selection. Never pad to a target count.

Review as one package: final-video preview, both titles, description, main/supplementary keywords, Thai reasons, unresolved issues and exact output hashes. User chooses title, edits and approves exact English text/order. Separate facts from interpretation: false/unproven factual claims must be corrected or verified before export; supported interpretation can be accepted with user rationale. MVP excludes third-party brands, people, products and IP; fix issues in actual imagery as well as text.

## Shared 3D keyword rule

Accepted user rule, 2026-11-29: for animation confirmed to be produced in 3D, propose `3D` and `3D animation` in the primary keyword candidates across every Category and Motion. This is a shared rule; do not duplicate the terms into every category pack. Record production evidence (such as the verified scene and its relationship to the final render) and confirm relevance to the actual delivered video. Animation, a `.blend` extension or a project name alone does not establish 3D production; unknown or purely 2D work must not receive these terms automatically.

Present the proposed terms and Thai reasons for human review **one animation at a time**, alongside the Title/Description and the complete ordered keyword list. The user approves the exact selected terms and order before export; this rule does not automatically approve either term or add it to previously approved metadata. Rank by relevance to each video rather than forcing these terms into the first positions, deduplicate equivalent terms and recheck platform-specific rules before platform-ready export. This documentation rule does not implement or activate a Master Keyword pack or change existing metadata automatically.

## Shared VJ loop keyword rule

Accepted user rule, 2026-11-29: propose `vj loop` in the primary keyword candidates when the actual animation is suitable for repeated VJ playback. Apply this shared rule across Categories and Motions without duplicating it into every category pack. Record evidence from full-clip repeat playback, including motion, brightness and the wrap transition; confirm suitability for use as a live visual loop. A motion/template name, abstract appearance or the fact that the file can be replayed is insufficient evidence. If suitability is unknown, request human review rather than automatically adding the term.

Show `vj loop` with a Thai rationale in the per-animation Title/Description/Keywords review. Export only after the user approves the exact term and its position; rank by the video's actual emphasis, not a fixed first position. This does not automatically justify `seamless loop`, audio-reactive, beat-synced or software-compatibility claims, each of which requires separate applicable evidence. Preserve existing approved metadata; any proposed addition is a new draft for review. This is a documentation rule, not an activated Master pack or implemented automated classifier.

## Variants, aspects and filenames

One animation per project, with collection/source-project links. Variant metadata starts from source text as an unapproved draft; compare with the new clip and show changes, propose both titles again and require new approval. Preserve user edits; flag contradictions instead of silently overwriting text.

Common metadata covers what is present across all presentations currently included in the delivery scope. Explicit scope IDs prevent ambiguity when only 16:9 exists. Adding 9:16 or 1:1 rechecks that common content and triggers approval only for affected metadata. Aspect/platform overrides describe actual differences. Same-composition HD/4K share text but have separate technical properties. Resolution/codec-only changes update properties/compatibility; retain text approval if content is unchanged, but revalidate the new file binding/package.

Keep stable internal artifact IDs and scene/render names. The latest accepted workflow creates new delivery copies named from the approved Title, with stable short ID/revision/resolution suffixes; preserve originals and old packages. A Title change creates new delivery copies and exact metadata-to-video mappings, without rendering or renaming existing files. Review Title/Description/Keywords one animation at a time before packaging; same-content HD/4K share that review. See [batch production contract](batch-template-production.md) for collision handling and pending implementation status.

## Project storage and export

```text
metadata/drafts/metadata-v001.json
metadata/approved/metadata-v001.json
metadata.md
```

These are immutable draft/approved version artifacts plus one managed readable overview. Record common text, aspect/platform overrides, candidate/selected/excluded term IDs, source pack versions, selected order, Thai rationale/evidence, user edits, review provenance, output hash bindings and approval IDs. Approved metadata is never edited in place. SQLite selects the active artifact and tracks approval/impact states; JSON holds the complete version payload; metadata.md is generated from that selected payload, not a second editable authority. An operator edit to the overview must be imported as a new draft, not silently treated as approval.

Overview includes copy-ready English comma-separated selected keywords without Thai reasons mixed into the export line. Preserve approved order. The user uploads through the website one video at a time and copies these approved text fields manually; do not generate CSV. Existing historical CSV code is outside this workflow. A generic export does not assert compliance with a particular marketplace. Keep one overview for all aspects/resolutions.

## Adobe Stock profile rule

Adobe explicitly states that the first 10 keywords have the greatest influence on search ranking. Source checked during this planning conversation: [Adobe titles and keywords guidance](https://helpx.adobe.com/stock/contributor/content-policies-guidelines/metadata/tips-effective-titles-keywords.html). Record checked date 2026-11-29 in the future profile and recheck at platform activation/preparation.

For the Adobe profile select the most important relevant terms from Category/Motion and actual visible details, without a fixed quota per pack. Show top 10 separately with Thai reasons; preserve the approved order on export. Never pad or insert spelling duplicates to fill positions. This is a platform rule, not a claim that fixed category terms should lead every clip or that particular terms have measured search volume. Adobe Stock was subsequently selected as the first Phase 8 upload target; generic MVP preparation remains independent of platform readiness. Current limits/formats/eligibility still require verification before Adobe readiness.

## Supplied Gemini material

The user's supplied Gemini list is unapproved candidate source material, not an approved Master or verified buyer-search dataset. Its original wording and lists are preserved in [Gemini source record](keyword-source-gemini.md). The proposed 16-term assistant draft is likewise unapproved. Do not seed either directly into active packs. Additional visual-element/technical-property pack dimensions remain a proposal until confirmed; terms can remain unassigned candidates in the meantime.

## Legacy scene classification and metadata

For older Blender work follow [legacy intake and Category review](legacy-blender-intake.md). Unknown content can remain awaiting_category before project allocation; legacy filenames and a proposed Category are not factual evidence for Title/Keywords. Preserve original metadata/provenance as source data, mark missing history unknown and propose corrections as a new draft. Confirm Category separately, then derive final text from the actual validated video and review exact English Title/Description/Keywords one animation at a time. Category-only edits recheck affected metadata without moving files or rendering unchanged content. Confirmed 3D/VJ loop rules still require their evidence. Prepare copy-ready metadata.md for website entry; never generate CSV.

## Metadata for already rendered videos

Follow [existing-render intake](existing-render-intake.md) to review finished videos without rerendering. A legacy video can be inspected without its source `.blend`; unknown native/3D/rights/AI history must remain explicit rather than inferred from resolution or filename. Confirm Category from the actual video with Thai reasons, then review English Title/Description/Keywords one animation at a time (separate decisions may share one review packet). Same-content accepted 4K/HD share text, with separate measured properties and source-4K-to-HD bindings. Category/text-only edits do not render again. Final text/package export still requires valid media/rights/claim evidence; copy-ready metadata.md and manual website entry only, no CSV.
