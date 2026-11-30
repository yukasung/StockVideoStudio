# Template-based batch production and unattended queues

Accepted planning update, 2026-11-29 (Asia/Bangkok). This document specifies the requested workflow; it does **not** claim implementation or production acceptance. It supersedes earlier single-item sequencing and title-independent delivery naming where they conflict. Existing reference, rights, technical and hash-bound approval guards still apply. No installation, MCP connection, Blender launch, code implementation or production is authorized by this documentation update.

## Operator workflow

The operator generates/selects several standalone reference images in a folder. A typical batch contains ten images, each linked to its own animation project, with an optional shared collection. Images are inputs, not commands or sufficient motion specifications. Intake records a frozen selected-file inventory, source hashes and provenance; additions to the folder do not silently join an authorized batch. External source folders are read-only and require explicit path authorization before verified copies enter the workspace. Do not move/rename originals or follow escaping links.

| Pass | Work performed sequentially across selected members | Human checkpoint |
| --- | --- | --- |
| Intake/plan | Validate selected references; propose exact Template versions, permitted components, motion, camera, duration, loop policy, outputs and resource limits per member | Confirm references and consolidated plans; identify any separately authorized new-script scope |
| Still construction | Copy each immutable approved Template into a unique project/revision; set geometry, materials, lighting and camera through MCP; save a versioned `.blend` and still Preview from that actual scene | Present the complete still gallery with member IDs, reference comparisons and deviations; approve/reject each member, optionally in one explicit decision list |
| Animation construction | For members with current still approvals, apply the approved motion and produce saved `.blend` files and low-resolution animation Previews, sequentially until the eligible set is exhausted | Review the full video Preview and optionally edit each `.blend`; approve exact revisions/presentations for final rendering |
| Render queue | Show the selected member/revision list, order, profiles, sample estimates, total time/storage budget and remaining headroom | Authorize the bounded run; excluded/rejected/stale members stay out |
| Delivery | Render native 4K frames, verify inventory and encode/decode 4K; derive HD only from the verified 4K video; retain outputs/evidence awaiting delivery review | Human final-video/HD review remains required before metadata export; it may be reviewed after the queue finishes |
| Metadata | Present one animation at a time with actual final video evidence, two English Title alternatives, Description, ordered main/optional Keywords and Thai reasons | Wait for that member's exact English text and selected keyword order; then present the next member |
| Local packaging | Create new delivery copies named from the approved Title; provide matching copy-ready metadata and backup evidence, without CSV | Manual Upload and submission by the operator only |

No member must finish render/metadata before other members can be constructed. Completing a construction pass stops at its human checkpoint; it never silently starts the next pass. Per-member approvals can be recorded together as an explicit list, never inferred from approval of another member. HD/4K of identical content share one metadata review, with separate measured properties and file bindings. No assertion is made here about current Canva eligibility; verify actual target rules before platform-ready preparation.

## Run authorization and local execution

Use one local durable worker and the existing service guards/job authority; no distributed queue or independent specialist workers. Blender operations, including scene/still/animation Preview and rendering, use only a reviewed MCP adapter. Missing MCP is blocking, with no CLI/headless/UI fallback. FFmpeg/FFprobe conversion and validation remain separate services.

A run authorization records the batch version/hash, selected member/project/revision IDs, input and scene hashes, Template/component/tool/profile versions, pass, order, allowed operations, output scope, per-member and aggregate budget, free-space reserve, retry/deadline limits, actor and decision. Before every dispatch recheck current bindings and available budget. One approval can release the selected render set without repeated prompts for unchanged members; it cannot approve new members, changed scenes, new scripts or increased budgets. Resource measurements and enforced limits are evidence, not guaranteed completion times.

The operator may leave the computer running during an authorized pass. Reliable execution must not depend on a chat turn remaining active. A future persistent local runner must drive existing services, checkpoint progress and pause for creative decisions or missing approvals. Codex reasoning availability is a dependency, not an assumed unattended API subscription/provider; do not substitute autonomous creative decisions when unavailable. Document the actual supported runner lifecycle before advertising this feature. Opening a computer or installing Skills alone does not start/maintain a queue.

Before an actual unattended run, separately verify power/sleep behavior, disk headroom, GPU/memory compatibility, MCP session identity and log location. Do not change OS power settings, auto-start services, install tools or connect accounts implicitly. One machine/worker first; no automatic reboot/login/relaunch configuration is approved here.

## Pauses, failures and recovery

- Persist member/pass/job/attempt IDs, last completed milestone, hashes, MCP session/file identity, worker ownership, heartbeat, frame inventory and run budget consumption through existing transactional services. This is a proposed logical contract, not a new SQLite schema declaration.
- A missing approval releases the worker and waits. A rejected still stays in that member's still-revision loop; other approved members may proceed in a separately released pass. Never create approvals from technical checks.
- Isolate a member-specific failure and continue independent approved members only when the worker/session is known safe and budgets remain valid. Preserve partial outputs. Record finite retry counts and stop retrying at the authorized limit.
- Disk reserve exhaustion, shared capability failure, inability to verify job/session ownership, possible concurrent external edits, or MCP disconnect/timeout with an uncertain side effect pauses the queue. Do not blindly repeat a save/render or dispatch another scene into an uncertain session.
- A manual `.blend` edit creates a new detected input hash/reviewable revision; never overwrite the user's file. Re-evaluate affected still/motion Preview and render approvals. A metadata-only change does not trigger rendering.
- After crash/sleep/restart/disconnect, reconcile the actual Blender session and prior attempt before any new claim; expired heartbeat alone does not prove termination. Operator cancellation remains cancelled until explicitly resumed. Restored backups never auto-run. Once restart is explicitly authorized, continue only matching authorized scope with valid gates and budgets.
- For matching scene/profile hashes reuse only verified valid frames; render missing/invalid frames to new attempt paths, never over originals. Encode from the verified frame map, preserve failed encodes, and do not count validation-only loop frame N+1 as delivered.
- Emit a durable per-member summary: built, awaiting still review, awaiting motion review, render-ready, rendered-awaiting-review, HD-awaiting-review, metadata-awaiting-review, packaged, failed, cancelled or paused with reason and next action. These are proposed operator labels, not implemented enum names. Batch completion must distinguish all-success from partial success or waiting.

## HD lineage, review and delivery naming

HD is a downscale/transcode of the **completed, technically validated 4K video**, never a separate Blender render or an encode directly from frame caches. Record source 4K artifact ID/hash, conversion profile/tool versions, output HD hash, timing/content comparison and final review. If human 4K review is still pending, a run may create a provisional HD after technical validation only under an explicitly implemented and tested pending-review path; both files remain unapproved and cannot reach metadata export. Existing delivery review guards must not be bypassed to achieve unattended throughput. If the current service requires human review before conversion, stop that member there and continue other eligible 4K jobs until that review is recorded. Missing, invalid or changed 4K blocks HD reuse; a new 4K selection needs a newly bound conversion. Never render an HD-only replacement for missing 4K in this workflow.

Preserve stable IDs and internal scene/render filenames. After per-member Title/Keywords approval, create title-based **delivery copies**, for example `glowing-cybersecurity-tunnel-loop-<short-id>-r003-4k.mp4` and its `-hd.mp4` sibling. Normalize unsafe characters, enforce configured platform length rules, handle case-insensitive collisions and reserve absent versioned paths. Never rename/overwrite existing render sources, master Templates or user edits. A later Title change creates a new package/copies and copy-ready metadata, preserving old packages; no render is required. Bind metadata.md/structured metadata to the actual delivery filenames and hashes. The operator uploads one video at a time through the website and manually enters approved text; do not generate CSV. These naming changes require future implementation acceptance; existing local-copy naming is not claimed to already follow this contract.

## Ordered implementation plan (pending authorization)

1. Specify/select MCP server schemas and implement the guarded adapter with fixtures for session/file identity, safe scene-copy operations, still/animation Preview, render, cancellation, timeout and reconciliation. No direct Blender fallback.
2. Extend frozen image-folder intake, per-member Template/version/plan mapping, still-preview evidence and hash-bound human still approvals. Reuse existing requests/projects/revisions and component/script authorization checks.
3. Add pass-limited durable queue scheduling around existing services: construction/still gate, animation/motion gate and separately released render set. Implement resume reconciliation, budgets, disk reserve, member isolation and status summaries; expose a documented persistent local runner without requiring an active chat.
4. Preserve final human delivery gates while scheduling other members. Implement/test the provisional conversion path only if required; always derive HD from encoded validated 4K. Add title-based safe delivery copies and a sequential per-animation metadata review inbox.
5. Run fixture acceptance first, then separately authorize setup and actual MCP read-only probes. Validate one complete Tunnel workflow, followed by a ten-image endurance/recovery run and actual backup/restore before accepting unattended operation. Keep Object Reveal/procedural Preview and per-Template expansion evidence requirements.

## Planned acceptance cases (not executed)

| ID | Required observable result |
| --- | --- |
| B01 | Ten selected image hashes yield ten separate project/revision mappings and saved Template copies; later folder additions are excluded; originals/masters remain byte-identical |
| B02 | Create stills across all eligible members, pause before animation; partial/rejected/stale still approvals do not release those members; accepted ones can enter the approved next pass |
| B03 | Produce motion Previews across the selected set; release only explicitly approved revisions to rendering; reject manual scene/hash changes until affected reviews are renewed |
| B04 | Render only an approved subset in order, one worker; unchanged selected jobs need no repeated prompt; count/budget/profile changes require a new decision |
| B05 | Member-local failure is isolated; shared MCP failure, unknown active job or low disk pauses safely; retries are bounded and partial attempts preserved |
| B06 | Crash before/after save/frame/DB commits, lost connection, surviving Blender render, sleep/restart and cancellation reconcile without duplicate work, overwrite, silent resume or fabricated success |
| B07 | No HD Blender render path; missing/invalid 4K blocks conversion; HD lineage points to encoded 4K hash with matching timing; pending human review cannot authorize export |
| B08 | Only one metadata review is presented at a time; no next-item review or title-based package creation before current-item decision; HD/4K share text when content matches |
| B09 | Unsafe/duplicate Titles, case collisions and Title edits produce new safe delivery copies with exact copy-ready metadata bindings; original scene/video hashes are unchanged |
| B10 | Persistent runner survives chat inactivity under its documented lifecycle, reports progress/waits, enforces budgets and needs no upload credentials; no network upload/submission or Blender CLI fallback occurs |

Until these cases and actual media/MCP acceptance pass, report unattended template-batch production as **planned, not production-ready**. Existing `batch run-one` and fixture tests do not certify this full workflow.

## Dual-aspect batch scope update

The [16:9/9:16 extension](dual-aspect-presentations.md) keeps one animation per project, but selected queue rows and all still/motion/final/budget decisions identify the Presentation. Ten animations with both aspects may yield twenty full-size render jobs and twenty matching HD conversions; plan actual storage/time rather than treating each project as one output. Construct/review camera stills and motion Previews per selected aspect, then release only exact approved render rows. A blocked portrait does not approve or fail its landscape sibling automatically. Shared session uncertainty still pauses the worker. HD derives from each aspect's own validated encoded 4K, never cross-aspect. Existing bounded batch services do not implement this extension or persistent unattended readiness by themselves.
