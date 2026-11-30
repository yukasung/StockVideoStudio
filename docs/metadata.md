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

Seed all planned categories as drafts; fully review Cybersecurity first. No prerequisite to finish all 20 categories before MVP. User-provided Master lists take precedence as source input, but only the organized version explicitly confirmed by the user becomes approved. Job-only terms can be approved for a video independently; promotion into a reusable pack requires separate complete review. Reusable preferences learned from edits also require explicit approval with category/style scope.

A library change produces an impact report, not silent edits to approved projects. Preserve original metadata/library versions. Confirm corrections per project; block metadata export if a known false factual claim remains. Library changes alone do not trigger re-rendering.

## Grounding and review

Inspect the full final rendered clip, representative frames and measured technical properties. If tools cannot inspect a temporal/visual detail, explicitly request human verification of that detail; do not claim full inspection from sampled stills. Reference images, project names and concept prompts cannot replace final-video evidence.

Propose two short English title phrases: visual and conceptual, with Thai rationale. Description is 1–2 natural English sentences describing visible content/motion and supported concepts; no hype or keyword stuffing. Keep resolution/FPS in technical properties. Statements of encryption/security are conceptual depictions, not assertions of real functional security. Seamless loop and production technique claims require applicable validation/production evidence.

Keywords include visible subjects and supported concepts; words and meaningful phrases are allowed. Use specific distinguishing terms first, broad terms only when adding real context. Deduplicate aliases without losing distinct meanings. Do not infer popularity/search volume from unsupported claims. Provide primary and supplementary candidates, evidence/reasons (especially ambiguous concepts and top ranks), and user-selected ordered export terms. Primary is the initial proposal; supplementary terms enter export only by user selection. Never pad to a target count.

Review as one package: final-video preview, both titles, description, main/supplementary keywords, Thai reasons, unresolved issues and exact output hashes. User chooses title, edits and approves exact English text/order. Separate facts from interpretation: false/unproven factual claims must be corrected or verified before export; supported interpretation can be accepted with user rationale. MVP excludes third-party brands, people, products and IP; fix issues in actual imagery as well as text.

## Shared digital keyword rule

Accepted user rule, 2026-11-29: include `digital` in the primary keyword proposal for Categories and actual videos that concern digital technology, data or digital systems. Relevant category candidates include Digital Technology, Artificial Intelligence and Cybersecurity; Sci-Fi, Finance, Corporate or other categories may also qualify when the video's content clearly supports that context. These examples are not unconditional category-wide approval. Apply the rule across Category/Motion combinations without duplicating a shared term definition into every Master pack, and deduplicate `digital` when already present.

Record the actual visible or clearly supported digital context with a Thai rationale and present the term for human review one animation at a time. Being computer-generated, 3D, neon, a tunnel or a loop alone does not justify `digital` as a subject keyword. The user approves the exact term and order before export; do not force a fixed ranking or change previously approved metadata automatically. This documentation rule does not approve draft Master packs or implement automatic keyword insertion. Manual website upload and copy-ready metadata without CSV remain unchanged.

## Shared abstract background keyword rule

Accepted user rule, 2026-11-29: make the exact phrase `abstract background` a shared keyword candidate for **every Category**, regardless of Motion. Store this as one cross-category rule rather than duplicating the term definition into every Master pack. Consider it for every animation's keyword proposal, including categories beyond Abstract Geometry; include it in the primary candidates when the actual video presents abstract imagery suitable as a background. Deduplicate the phrase when already present.

All-category availability does not mean every video qualifies: a literal subject shot or other non-abstract content must not receive an unsupported keyword merely because it belongs to a Category. Show the applicability decision and Thai rationale during the per-animation metadata review; if unsupported, explain its omission for that job. The user confirms the exact selected terms and order before export. Do not force a fixed rank, alter previously approved metadata automatically, or treat this rule as approval of draft Master packs. Manual website upload without CSV remains unchanged.

## Shared particle keyword rule

Accepted user rule, 2026-11-29: propose `particle` in the primary keyword candidates for any animation with visible particle elements, across every Category and Motion. Judge the actual delivered video, not the project name, catalog label or presence of an invisible particle system. Visible particle imagery may be made with Geometry Nodes, instancing, keyframes or another verified technique; the keyword does not require Blender's legacy particle system or imply simulation/baking.

Provide a Thai rationale tied to actual video evidence and review the term and its position with the user one animation at a time before export. Deduplicate `particle`/`particles` as equivalent word forms rather than inserting both automatically; preserve the exact form selected during review. Do not force a fixed rank or modify existing approved metadata without a new draft/decision. This is a shared proposal rule, not an approved Master pack, automatic classifier or permission to enable simulation. MCP-only, HD from encoded 4K and manual website upload without CSV remain unchanged.

## Shared neon keyword rule

Accepted user rule, 2026-11-29: propose `neon` in the primary keyword candidates for any animation whose actual delivered video visibly presents neon-style lighting, luminous outlines, tubes or a clearly neon color treatment. Apply across every Category and Motion, regardless of whether the look uses emissive materials, lighting or compositing. A style/project name, emission setting or bright color alone does not establish a visible neon look; ground the proposal in the final video.

Show a Thai rationale and let the user confirm the exact term and order in the per-animation metadata review before export. Deduplicate `neon` when already present, rank by actual prominence rather than a fixed position, and do not infer physical neon-gas lighting or other production facts from the artistic look. Preserve existing approved metadata; additions require a new draft/review. This shared rule does not activate a Master pack, execute compositing or expand production scope. MCP-only and manual website upload without CSV remain unchanged.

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

## Audio Visualizer category

The user added Category `audio-visualizer` (Audio Visualizer). The catalog entry and seed terms `audio visualizer` and `music visualization` are draft candidates, not approved Masters or render capability. Use for animations representing sound/music through visual patterns such as bars, spectra, waveforms or pulses. Category is separate from Motion `audio-waveform`: a visualizer can use other supported motion forms, while a generic wave is not necessarily an audio visualizer.

Actual audio reactivity, frequency analysis or beat synchronization requires production evidence tied to the actual video; an audio-free representational animation must not claim real audio analysis/sync without that evidence. If real audio drives production, record cleared source/rights and processing provenance separately; this category does not authorize audio installation, generation, simulation or an output audio stream. Confirm Category and exact Title/Keywords per animation. Shared `digital`, `abstract background`, `3D` and `vj loop` rules apply only with their existing evidence/review conditions. Manual website upload without CSV remains unchanged.

## Landscape and portrait metadata scope

Follow [dual-aspect presentations](dual-aspect-presentations.md): one project metadata.md covers included 16:9/9:16 outputs, with common English text only for content visible in every included aspect and explicit per-aspect overrides when composition differs. Review one animation at a time, showing both final videos/technical variants and exact common/override Title/Keywords selections. Approval of landscape text does not approve unseen portrait content. HD/4K of unchanged content within one aspect share text but have separate technical/file/lineage bindings. New Title-based delivery copies include aspect and resolution (16x9/9x16, 4k/hd); originals are not renamed. Category/text-only changes do not trigger render. No CSV; the user copies approved text into website fields one file at a time. This is planned scope, not enabled portrait metadata/production support.

## Revised portrait Full HD target (2026-11-30)

The [latest output profiles](dual-aspect-presentations.md) provide landscape 4K plus derived landscape HD and directly rendered portrait 1080×1920. Portrait FHD is not a converted 4K derivative; record its actual saved scene/camera/render evidence (or honest imported provenance), with no fabricated 4K/convert record. One metadata.md still covers all selected files, with common visible content and explicit aspect overrides; never describe portrait as 4K merely because landscape is 4K. Delivery names use 16x9-4k, 16x9-hd and 9x16-fhd. Per-animation Category/Title/Keywords approval, source preservation and manual website entry without CSV remain unchanged.

## Optional portrait and buyer rotation

Common metadata covers actual selected delivery files. A landscape animation reviewed as suitable for stock buyers to rotate still supplies only landscape files when the operator confirms separate portrait production is unnecessary. No portrait-specific metadata/file claim is inferred, no buyer-return video is requested, and rotation suitability is not automatically a Keyword. If proposing any buyer-rotation usage statement, ground it in full-clip direction-specific evidence and obtain exact English-text approval per animation. Source/video changes require affected assessment and text review. Keep ordinary Category/Title/Keywords gates, source preservation and no-CSV manual website upload.

## Landscape-first batch review timing

A batch's portrait/rotation decisions occur per animation after landscape scene construction and the eligible landscape motion-Preview pass. No Title/Keywords or final rotation claim is approved from that early construction alone. Buyer-rotation suitability is rechecked on final landscape 4K/HD; selected portrait files receive their own final-content scope before the per-animation exact metadata review. One metadata.md and no-CSV manual website upload remain unchanged.
