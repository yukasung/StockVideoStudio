# Phase 6 — metadata and local preparation

Implemented under the user's authorization to continue through Phase 8 on 2026-11-29 (Asia/Bangkok). Actual MVP acceptance still requires the deferred Blender/Reference/Preview/native/HD evidence. Fixture preparation is explicitly labelled and never makes real media platform-ready.

`Metadata` reuses the schema-3 repository, guarded artifacts, existing metadata jobs/claims and Phase 5 approvals. It requires the approved native render and its actual approved HD derivative, with matching source hash and one explicit MVP presentation. Metadata jobs may depend on their presentation's conversion job; unrelated outputs remain rejected. Missing/stale/rejected video review blocks drafting/preparation. No new schema or dependency is introduced.

The creative Skill proposes English text from the actual whole clip, stills and measured technical properties. Python validates/contracts/persists; it does not claim semantic understanding from filenames. Required draft data: two titles (`visual`, `conceptual`, each `text` and `reason_th`), `title_choice`, natural 1–2-sentence `description`, candidate `keywords`, ordered `selected` term IDs, factual/interpretive `claims`, `rights`, `ai_usage`, `inspection` and preserved `user_edits`. English text is exported; Thai reasons remain review material. Each keyword has `id`, English `text`, `pool` (primary/supplementary), `reason_th`, observation `evidence`, `claim` (visible/concept/technique), and an exact approved `pack` reference or null for job-specific terms. Technique terms need `production_evidence` file bindings including the actual native Scene; a production label/string alone is insufficient. Category/visual style/technique/motion packs are independently resolved; words/aliases are deduplicated, never padded. A pack must match the project's classification and retain its exact approved version/hash. Seeds and submitted Gemini terms remain unapproved.

`claims` separate facts from interpretation with evidence bindings and Thai reasons. Rights evidence must be present/resolved; MVP disallows brands/people/IP in imagery and text. Recorded intake AI use cannot be omitted from metadata. Production AI history and platform disclosure are separate. A human must resolve whole-video/still/technical inspection gaps; source concepts/reference names cannot substitute for final video evidence. Shared HD/native text excludes resolution/FPS claims; those stay in per-file technical properties. A seamless claim requires reviewed loop outputs. Deterministic validation cannot establish all meanings/IP claims: the explicit review checklist remains mandatory.

`request` makes a new immutable draft job; `build` writes its package/report and waits. `inspect` exposes the two titles, chosen English text, exact output hashes, main/supplementary candidates, selected order, top-ten Thai reasons and copy-ready comma list. `review` records approved/rejected findings against the exact packet; `complete` recovers a genuine saved approval. Both Workflow.finish and dependency reuse require the human record; a direct generic visual-pass cannot substitute. Latest rejection or a factual/rights `hold` blocks export. Corrected content requires a new draft; original records persist.

Reusable preferences are a separate proposal/approval artifact scoped to a category or style, grounded in an approved source edit. They are never learned/promoted automatically and remain per-video review guidance; job-only edits stay in the draft. `preferences`, `preference-propose` and `preference-approve` expose this distinction.

Source metadata is read as a historical draft basis with a field diff and preserved previous user edits, including when the previous job was invalidated. It never auto-approves a variant. `rebind` is narrower: same project, unchanged scene binding, common semantic scope and exact English payload; current output reviews must pass. It carries historical text approval into the new technical binding, records the operator's reason and depends on the historical review remaining approved. Changed scene/text/scope requires fresh review. `impacts` reports projects using a particular old pack path without rewriting their text or rerendering.

One managed `metadata.md` serves native/HD. Immutable overview intents retain previous hash/body before updating the system-owned cache; interrupted replacements reconcile. Unknown/user-edited overview bytes are preserved and rejected for overwrite; import edits into a new draft. Old approved text and metadata records are never replaced. `prepare` writes a hash-registered local submission record only: `generic_prepared`, or a separately checked `platform_prepared`; it makes no network call. It does not certify the entire MVP checklist, actual expansion probes, memory/thermal performance or restore acceptance.

## Adobe profile and sources

Adobe Stock was selected as the first Phase 8 target. Generic preparation remains independent. Platform profile publication requires an explicit reviewer, exact official source set, checked date and expiry within at most 30 days. The date clock uses Asia/Bangkok. Preparation/upload rechecks expiry, original profile binding, actual output evidence and an explicit AI classification/disclosure decision with reason/evidence. AI-reference-only classification is a human policy interpretation, never inferred from using Blender. Unknown classification/rights stays blocked.

Reviewed official sources on 2026-11-29:

- [Video specifications](https://helpx.adobe.com/stock/contributor/submit-your-content/submit-videos/technical-requirements-for-video-submissions.html): production checks use approved HD/UHD sizes, 5–60 seconds, supported rational FPS, H.264 MP4 and at most 3,900,000,000 bytes.
- [Titles and keywords](https://helpx.adobe.com/stock/contributor/content-policies-guidelines/metadata/tips-effective-titles-keywords.html): relevant order and top-ten priority. This page states up to 49 keywords.
- [Video upload guide](https://helpx.adobe.com/stock/contributor/submit-your-content/submit-videos/submit-videos.html) and [CSV requirements](https://helpx.adobe.com/stock/contributor/manage-your-portfolio/csv-requirements-content.html): these state up to 50 keywords. The implemented common profile deliberately uses the intersection **5–49**, preserving this discrepancy for recheck instead of padding or assuming 50 everywhere.
- [CSV requirements](https://helpx.adobe.com/stock/contributor/manage-your-portfolio/csv-requirements-content.html): title at most 70 characters, without commas/special characters; filename at most 30 characters. The service constrains CSV titles to ASCII letters/numbers/spaces and basic apostrophe/hyphen; any incompatible title needs a newly approved draft.
- [Generative AI guidelines](https://helpx.adobe.com/stock/contributor/submit-your-content/submit-generative-ai-content/generative-ai-content-guidelines.html): rights/disclosure review is required. Generated-content classification requires the AI flag. No automated eligibility or IP clearance is claimed.

A profile is a versioned review record for the implemented rules; it is not an automatically fetched policy certification. Recheck these official pages when activating a real profile/preparing a real submission. Fixture profiles cannot pass the real transport guard.

## CLI

Use the pinned existing interpreter with `-B scripts/studio.py`; global workspace/database options precede the command.

```text
metadata request <native-job> --hd-job <hd-job> --file <draft-json> [--source-job <old-metadata-job>]
metadata build <job>
metadata inspect <job>
metadata review <job> --file <review-json>
metadata complete <job>
metadata overview <job>
metadata hold <job> --actor <alias> --reason <text>
metadata impacts <pack-path>
metadata preferences <project-id>
metadata preference-propose <metadata-job> --file <scoped-rule-json>
metadata preference-approve <proposal-artifact> --actor <alias> --reason <text> --binding <proposal-sha256>
metadata rebind <source-job> --render-job <native-job> --hd-job <hd-job> --actor <alias> --reason <text>
metadata profile-create --file <profile-json>
metadata prepare <job> [--profile <profile-path> --disclosure <disclosure-json>]
```

Review JSON: `actor`, `decision`, `reason`, exact inspect `binding`, and checklist booleans `whole_video_reviewed`, `titles_description_accurate`, `keyword_relevance_order`, `job_terms_reviewed`, `facts_verified`, `interpretations_accepted`, `rights_ai_reviewed`. These are trusted local human attestations, not authentication or automatically measured facts. Do not invoke approval commands merely because implementation was authorized.


Current upload policy (2026-11-29): the user uploads/submits manually in Adobe Contributor Portal. SFTP/programmatic transport and its account/authorization CLI routes are retired. Local metadata/video/CSV preparation and human-reported outcome records remain active; historical code/receipts are retained. See [manual upload contract](phase-8-adobe-upload.md).

## Planned metadata entry from imported finished videos

See [existing-render intake](existing-render-intake.md). Its future import-specific accepted-video contract must supply genuine technical/visual/rights evidence to metadata without fabricating Scene/render lineage. Current service APIs are unchanged and must not be bypassed. Category and exact English text/order are confirmed per animation; native-resolution/3D/VJ claims require evidence. Prepare copy-ready metadata.md for manual website entry, no CSV. No actual video import or metadata job is executed by this documentation update.
