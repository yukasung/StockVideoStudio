# Phase 1 foundation acceptance

Observed 2026-11-29 (Asia/Bangkok), in the existing StockVideoStudio checkout. Phase 1.8 was explicitly authorized; this report accepts the implemented foundation on the current host, not the production MVP or unexecuted platforms. Phase 2 remains unstarted.

## Result

**178 tests discovered: 177 passed, 1 Windows-only junction test skipped.** Executed using the existing pinned Python 3.12.15 on macOS arm64, SQLite 3.53.1. No dependency installation. Command:

```text
python -B -m unittest discover -s tests -q
```

The prior Phase 1.7 suite had 149 cases; Phase 1.8 adds 22 backup/recovery cases, 4 Git-policy cases and 3 CLI cases. Existing no-overwrite, containment, configuration/catalog, hierarchy/impact, transaction/artifact, claim/cancel/resume and approval-gate tests remain passing. No production assets were inspected or modified.

| Step | Accepted observable foundation behavior | Limits |
| --- | --- | --- |
| 1.1 | Portable environment helper and exact interpreter checks; doctor reports foundation_ready=true and production_ready=false | This Mac executed; other operating systems require runs |
| 1.2 / T01 | Relative workspace relocation, containment, collision/link rejection, exclusive writes and protected masters | Windows junction case skipped on macOS; trusted local filesystem |
| 1.3 / T02 | Strict portable JSON contracts, independent catalogs, versioned source/draft/approved keyword review services | Actual seeds and Master Keywords remain drafts, not publication approval |
| 1.4 | Project/Revision/Shot/Presentation/Output relationships and scoped invalidation rules | Future format/engine/multi-shot contracts do not implement production executors |
| 1.5 | SQLite migrations, immutable events/artifacts, registered hashes, recoverable intents and manifest projections | No renderer/format validation or authenticated human UI |
| 1.6 / T11 subset | Single running claim, cancellation acknowledgement, process-probe interruption recovery, explicit resume and hash-bound stage decisions | No unattended scheduler, distributed worker or real render recovery |
| 1.7 / T03 subset | CLI and project entry Skill use deterministic services/guards and redact operational errors | Eight specialist Skills and creative/production routes remain unimplemented |
| 1.8 / T13 subset | Actual-index Git audit plus 23 ignore/trackability probes pass | Selected LFS tracking remains deferred; no historical/content secret certification |
| 1.8 / T14 subset | Consistent SQLite snapshot and isolated restore preserve artifacts, hierarchy, history, interrupted jobs and exact metadata-approval evidence | Synthetic media/evidence, local storage only; no disaster-recovery timing claim |

## Recovery evidence

The automated drills restore schema-1 and schema-2 databases into new nested workspace roots, reopen them and verify integrity, foreign keys, registered artifact status, relative paths and history. A synthetic render→metadata→prepare sequence preserves its metadata approval and interrupted job status/attempt; restore does not invoke claim/resume. A WAL-source snapshot reopens without copied sidecars; repeated verification leaves snapshot contents unchanged.

Protection tests reject occupied backup/restore identities, unsafe/external destination paths, links, unresolved LFS pointers, corrupt payloads/manifests/receipts, changed registered artifacts, changed job input evidence, source mutation during capture, missing DB, missing quiescence and running/cancellation-pending claims. Interrupted copy/restore attempts are retained and cannot be merged/reused. Saved-catalog verification succeeds even when the live catalog is corrupted. Original file hashes and DB history stay unchanged by successful drills. A local fixture Git bundle verifies and contains its original commit; no remote is added.

An additional real-checkout **source-only** rehearsal completed using the operator CLI:

- Snapshot: `runtime/backups/phase-1-8-source-rehearsal/`; verify reported **59 members**, database=null, source_only=true.
- Restored workspace: `runtime/restores/phase-1-8-source-rehearsal/`; hashes checked during copy and recovery review record written successfully.
- Receipt: `runtime/restores/phase-1-8-source-rehearsal/runtime/restore-review.json`; review_required=true, resume_allowed=false, no job resumed.
- Git history bundle retained inside the recovered runtime/restore-information directory. The rehearsal captures the dirty working-tree files at that point, before this final acceptance report; it is not a claim that the uncommitted implementation equals HEAD.

The actual root runtime/studio.sqlite3 remains **absent**; no production project/database was fabricated for this phase. Full recovery evidence comes from retained isolated fixtures under ignored runtime/repository-tests/. Local recovery copies and all partial attempts remain in runtime/, excluded from Git. See [recovery instructions](phase-1-8-backup.md) before using a copy.

## Git and Skill checks

Actual-index audit: **53 tracked files**, zero policy findings, zero missing exclusions and zero blocked intended tracking probes. No files were staged, committed or pushed by this task. .gitignore now additionally covers unreviewed assets/intake, the workspace writer lock, SQLite journal variants and case-independent Blender/video filenames. .agents/skills, AGENTS.md, documentation, source, clean configuration, catalogs, keyword libraries, prompts, scripts and tests remain eligible for review/staging. Git LFS remains unconfigured; large/unapproved binaries are held locally.

Entry Skill routes and linked contracts were checked against CLI help and services. Restricted frontmatter/name/description and local links were checked with the standard library. The bundled general Skill validator needs unavailable PyYAML, so that optional validator was not run; no package was installed. This is not a claim of full YAML-tool validation.

## Remaining limits and stop point

Only macOS arm64 has executed evidence. Windows/Linux compatibility is designed and partly exercised through portable path tests, but must be checked on those hosts. Doctor finds no Blender, FFmpeg, FFprobe or Git LFS on PATH/config; their installation, GPU/build compatibility and production tests remain pending. The source Tunnel .blend/texture inspection remains deferred until before Phase 3.

Local snapshots share the source disk. Offsite copies, retention cleanup, encryption/transport, hostile-process defenses, production-scale disk/time budgets and a full disaster drill are not implemented/certified. Restore review is an advisory operator handoff, not a newly authenticated gate; verify successful completion and host/process/toolchain state before explicitly resuming work through existing guards. No recovery action authorizes publication or changes past approvals.

Phase 1 is complete for current-host foundation review with these explicit limitations. Stop here. Phase 2, package installation, production rendering and Git commit/push need their own user instructions.

## Subsequent authorized work

This report retains the observed Phase 1 baseline. The later user-authorized [Phase 2 capability-only acceptance](phase-2-acceptance.md) covers Concept/Reference intake, with actual production Reference waiting and Phase 3 unstarted.
