# Roadmap, operations, and decisions

Status: proposed 2026-11-28. Approval of Phase 0 documents does not imply approval of external actions or installation.

## Release gates

| Gate | Phases | Outcome |
| --- | --- | --- |
| Specification | 0 | Consistent documents and explicit decisions; stop for user approval |
| Safe foundation | 1 | Portable paths, tested guards/state/backup, capability report |
| Directed production | 2–4 | Original verified reference, tunnel scene, reviewed preview |
| First MVP | 5–6 | Validated Tunnel 4K/HD, approved generic metadata/history; two reviewed Preview probes; platform preparation after target selection |
| Operational expansion | 7 | Batch diversity, template library, providers and restore rehearsals |
| Optional controlled upload | 8 | Authorized draft upload; submission remains human-only |

Use the detailed objective/scope/dependency/deliverable/acceptance/test/risk/exit definition per phase in [plan](plan.md). No deadlines are committed before tool setup, hardware inspection, storage budget and an actual render benchmark.

## Git strategy

Git initialization and initial push were completed in a separately authorized task (main, b594e73). Do not repeat initialization. Track Python source, project skills, docs, portable JSON config, catalogs/keywords, reusable prompt recipes, platform policy profiles, scripts and tests. Track dependency declarations/locks when introduced. Use small commits associated with requirement IDs and phase exits; a local repository with normal branches is sufficient.

Design `.gitignore` before the first implementation commit: ignore `projects/` entirely; `runtime/` entirely (database, WAL/SHM, jobs, cache, frames, logs, backup staging); `.env` and credential/local config files; `platforms/*/records/`; Python caches/environments; Blender autosaves; temporary encodes and OS files. Per-project concepts/prompts/metadata are protected by production backups, not accidentally tracked alongside sensitive project media. Reusable prompt recipes in `prompts/` are tracked. Check candidate staged files before each commit; do not print secret contents.

Use explicit `.gitattributes` paths for selected immutable `templates/blender/<type>/<version>/master.blend` and licensed reusable binary assets. Do not apply an indiscriminate LFS rule for all `.blend` or all videos. Git LFS requires authorization to install if absent, a chosen remote/storage budget, and a restore check that fetches real objects rather than pointer files. Keep masters/assets in production backups too. An unavailable LFS remote must not destroy the only copy of a master.

JSON/text changes use normal Git. Produced `.blend` scenes, references, previews and final videos remain outside normal Git/LFS tracking under projects. Never rewrite or delete existing history/assets as part of setup. A future artifact cleanup policy is separately approved; no automatic pruning is implied.

## Backup and recovery strategy

Production assets stay inside the workspace in normal operation. An external disk or encrypted offsite backup is a backup copy, not an active production workspace. No backup destination is configured or written during Phase 0; obtain authorization before using external storage/accounts.

Back up the Git repository/config/catalog/prompt/skill versions, actual LFS masters/assets, all production projects/references/scenes/previews/finals/metadata, platform records, and consistent SQLite snapshots. Include intake for unfinished concepts/references and logs/history needed for recovery. Frame caches can be excluded if rebuildability is proven and the operator accepts rerender cost; never exclude the only source for an unfinished job. Credentials use a separate approved secret recovery mechanism rather than plaintext project backups.

Proposed procedure:

1. Pause queue claims and stage mutations at a safe boundary; verify active processes are quiescent for a workspace-consistent snapshot. Preserve cancelled/interrupted attempts.
2. Create a uniquely named SQLite snapshot inside `runtime/backups/<snapshot-id>/` using the supported backup API. Never copy only the main file from an active WAL database.
3. Record snapshot event sequence and create a backup manifest containing included workspace paths, byte sizes/hashes, config/tool/template/profile versions and pending job inventory. Ensure selected artifacts do not change while constructing/copying the snapshot set.
4. Verify the SQLite snapshot with integrity and foreign-key checks; hash-check copied artifacts. Resume work after the immutable snapshot set is established; external copy may continue from that set.
5. Copy the snapshot set to the approved backup destination with encryption/access control as appropriate; record verification and retention status. Backup copies never become working asset paths.
6. Restore to a new isolated workspace, verify integrity, hashes, actual LFS data and relative paths, run capability checks, reconcile incomplete jobs and unknown uploads, then explicitly approve resumption. Never overwrite the damaged/original workspace during a restore rehearsal.

Proposed target service levels, subject to storage/operator approval: snapshot after every completed project and before schema changes, daily backup during active production, RPO ≤24 hours for in-progress history plus immediate final-project backup, RTO ≤1 working day after tools/storage are available. Proposed retention: 7 daily and 4 weekly restore points plus one verified milestone snapshot. Retention does not authorize deletion; keep existing snapshots until an operator approves pruning. Capacity must be measured; immutable snapshots and lossless frames can be large.

Aim for three copies across two storage types, including one offsite, once approved. Schedule restore rehearsals after backup changes and before first MVP sign-off. Do not claim these targets are achieved until the actual destination and restore have been tested. SQLite's [backup documentation](https://sqlite.org/backup.html) describes consistent database copying; application-level quiescence and asset manifests provide the wider workspace consistency required here.

## Optional asset migration

No migration was performed. No source paths beyond bounded inspection are known. After the operator supplies and authorizes source roots:

1. Inventory read-only: paths, sizes/hashes, Blender versions, dependencies, license/creator, AI provenance and potential duplicates. Do not auto-execute embedded scripts or resave source files.
2. Classify reusable master candidates, reusable assets, legacy production projects, and unsupported/uncertain-rights items. Produce an explicit source→destination copy mapping and storage estimate.
3. Review compatibility in an authorized isolated copy; do not mistake a production scene for a clean parameterized master. Propose a new master version only with authoring approval.
4. Obtain approval for the concrete inventory/mapping before copying. Preserve source bytes/path; never rename/move/delete originals. Resolve collisions with new IDs/versions, not overwrite.
5. Copy selected assets into workspace directories, verify hashes/licenses/dependencies, and register legacy history with incomplete/unknown fields explicitly marked. Do not fabricate references or validation for old work.
6. Reopen copies in the selected Blender build, relink/pack approved dependencies inside the workspace, validate, and back up the imported set. Leave unapproved items untouched.

## Decisions requiring approval or confirmation

| ID | Decision | Recommendation / when needed |
| --- | --- | --- |
| D01 | Start Phase 1 | Approve foundation only; stop after Phase 0 until instructed |
| D02 | Development OS/Python/tool installs | Current macOS first, Windows as a tested portability target; Python 3.11+ and exact Blender/FFmpeg builds chosen after capability review. Separate installation authorization required |
| D03 | Initial target platform and upload method | Undecided: generic metadata first; choose before platform-ready preparation, not before generic metadata drafting; manual submission |
| D04 | Reference provider and containment | Manual import or workspace-output API/ComfyUI for strict containment; built-in generation requires a specifically approved external-staging/copy exception if its output starts outside workspace |
| D05 | Provider budget/data handling and rights | No automatic paid fallback; authorize provider, budget, what leaves machine, and acceptable license evidence before use |
| D06 | Actual MVP delivery profile | Proposed 10 s, 30 fps, 4K plus HD, silent SDR. Confirm container/codec/color pipeline against selected platform before final render |
| D07 | Template source and master authoring | User has existing Tunnel source; inspect read-only before Phase 3 once supplied, then authorize adaptation of a copy. Source not yet supplied; not a Phase 1 prerequisite |
| D08 | Similarity/loop thresholds | Calibrate with good/broken examples in Phases 2/4; retain human review. No claim of automatic proof of originality |
| D09 | Backup destination, retention and capacity | Approve external backup storage and measured targets before production sign-off; deletion/pruning separately authorized |
| D10 | AI-reference-only disclosure interpretation | Record actual use; obtain operator decision against current chosen-platform policy before preparing eligible submission |
| D11 | Legacy source inventory/migration | Optional, later; authorize source roots and exact copy mapping. No migration implied by Phase 1 approval |
| D12 | Hardware/render/storage budget | Measure safe limits before large renders/batches; MVP worker concurrency remains one |

These are staged decisions, not a request to approve everything now. D01 is the next action. Missing later choices block their dependent stage while independent approved work can proceed.

## Principal risks and mitigations

| Risk | Consequence | Mitigation / gate |
| --- | --- | --- |
| Unavailable/incompatible render tools | Production cannot run | doctor, pinned versions and real capability smoke test before Phase 3 |
| Eevee loop/temporal artifacts | Visible seams despite matching transforms | Periodic design, validation-only endpoint, temporal metrics and human repeated playback |
| Near-duplicate content | Weak catalog or rejection | History descriptors, exact hashes, similarity review, batch reservations/diversity |
| Reference provider unavailable or writes externally | Workflow/containment conflict | Explicit waiting state; manual import; no silent external-staging exception |
| Unknown rights or platform AI classification | Ineligible submission | Separate provenance from disclosure, current official policy and human disposition |
| Platform keyword/codec rules drift | Invalid preparation | Versioned sourced profile rechecked at preparation; uncertain rules block readiness |
| Crash during file/DB writes | False success or orphan artifacts | Unique attempts, hashes, transactional event/state update and reconciliation |
| Large frames/backups fill disk | Failed render or database writes | Capacity preflight, conservative free-space reserve, one worker, no unauthorized cleanup |
| Global skill or original asset changes | Cross-project breakage/data loss | Reuse through wrappers; read-only inspection and copy-only approved migration |
| Upload retry duplicates or submits | Unintended external action | Exact authorization, remote reconciliation, human-only submission; manual-only targets when necessary |

## Recommended next phase

Approve Phase 1: safe workspace foundation, state/manifest contracts, initial catalogs, capability reporting, and Git/backup policy. Before any install, present the required tool/version choice under the user's installation authorization rule. Do not start real reference generation, Blender production, migration, upload, or submission as part of that approval. Phase 0 ends with this specification and a report to the operator.

## Interview implementation order

Follow [Phase 1 steps](phase-1.md). Independent visual-style definitions live in styles/; approved text/config library versions are Git-tracked while binaries await LFS approval. Review exclusions for assets/intake/ before actual receipt; no binary intake or ignore-rule edits are performed by this documentation revision. Backups include copied dependencies, source intake, project frame caches where needed, approved metadata and Master source/review provenance. Snapshot/restore tests use a workspace-contained isolated directory; external backups remain separately authorized copies.
