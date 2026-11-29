# Phase 8 — manual Adobe Stock upload preparation

Current decision, 2026-11-29 (Asia/Bangkok): the user will upload manually in Adobe Contributor Portal. SFTP and all programmatic uploads are retired. No SFTP client, curl capability, host key, account configuration or stored credentials are required. The application neither uploads nor submits content, including through browser automation.

The latest user workflow uses one-file-at-a-time website upload and manual metadata entry, with **no CSV generation**. The system retains approved metadata, actual-video/rights/AI-policy checks, local file preparation and human-recorded outcomes. Actual media/platform readiness still requires the real production evidence described in [Phase 6](phase-6-metadata-preparation.md). Fixture media is never real stock-ready content.

`metadata prepare` creates a local generic record, or an Adobe-prepared record with a current reviewed policy profile and disclosure decision. `upload prepare` takes the Adobe-prepared record and one selected variant (native or HD). It creates a verified copy with a short descriptive filename and immutable package record inside the project, preserving original final videos. No account/credential or network access is involved. `upload inspect` shows that exact file, hash and metadata binding. Provide copy-ready English Title, Description and comma-separated approved Keywords in metadata.md, mapped to the prepared video filename/hash. Do not invoke `upload csv`; its historical implementation/tests remain present, but it is excluded from the current workflow. Original export names remain unchanged.

The user selects one prepared video at a time in Contributor Portal, manually enters the approved Title/Description/Keywords where supported, checks category/releases and AI disclosure, then submits personally. The application cannot infer whether any of these actions occurred. `upload record-status` records only an explicitly reported Portal outcome and local evidence; it performs no external action. Stale policy blocks creating a new export package, while historical status/evidence can still be recorded against its original package binding.

```text
upload readiness
upload prepare <adobe-preparation-artifact-id> --variant native|hd
upload inspect <package-artifact-id>
upload status <package-artifact-id>
upload record-status <package-artifact-id> --file <human-status-json>
```

Status JSON contains `actor`, `reason`, the exact inspect `binding`, `status` and an evidence binding (`path`, `sha256`, `bytes`). Supported observations: uploaded, not_uploaded, unknown, submitted, accepted, rejected. Record the human upload before its submission/moderation result. Initial state is manual_pending; submitted becomes true only after an explicit human-reported submission result, never from preparation or upload alone.

There are no active CLI account-propose/account-enable/request/authorize/send commands. The historical CurlSFTP adapter refuses direct execution by project policy, and historical Uploads.send rejects real transports. Its mock-only regression tests preserve earlier recovery/receipt coverage; they do not authorize or enable SFTP. Existing records/code are retained without deleting files or history. `upload legacy-status` and `upload legacy-reconcile` can inspect/reconcile old uncertain records locally, without any resend or network call.

Reference pages for manual preparation remain [Adobe's video upload guide](https://helpx.adobe.com/stock/contributor/submit-your-content/submit-videos/submit-videos.html), [CSV requirements](https://helpx.adobe.com/stock/contributor/manage-your-portfolio/csv-requirements-content.html) and the policy sources in [Phase 6](phase-6-metadata-preparation.md). Recheck current rules before actual stock preparation. Implementation/testing performs no upload or submission.
