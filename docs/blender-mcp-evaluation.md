# Blender MCP evaluation and adapter plan

Research date: **2026-11-29 (Asia/Bangkok)**. Scope: read upstream documentation and selected source, inspect existing local service seams, and propose an adapter/test plan. No third-party code was installed, imported or executed; no Blender/MCP session was started or contacted. This is a **conditional recommendation**, not an approved deployment or production compatibility certificate. Preserve MCP-only, Manual Upload, encoded-4K-only HD and per-animation English metadata review.

## Recommendation and candidate comparison

Recommend **djeada/blender-mcp-server**, using its authenticated local **bridge** behind StockVideoStudio services, as the first candidate for fixture-based adapter development. Do not yet enable unattended production. Pin both the server and add-on to the same reviewed source revision and capture actual tool schemas before any separately authorized connection. Source package metadata identifies version 0.2.0 (beta), Python >=3.10 and dependencies jsonschema>=4.18 and mcp>=1.20.0,<2; the source commit is the review baseline, not a claim that a matching published package was verified. Existing project Python 3.12.15 meets that declared Python range, but no runtime compatibility has been tested.

| Candidate / reviewed source | Fit and limitation | Decision |
| --- | --- | --- |
| [djeada/blender-mcp-server](https://github.com/djeada/blender-mcp-server/commit/bdab41ed9571e23a83771fcd1dd674039ec9e51c) — `bdab41ed9571e23a83771fcd1dd674039ec9e51c` | Typed project, material, camera, animation and render tools; authenticated bridge, policy restrictions and session generation. MIT. Native renders are synchronous; async Python jobs do not guarantee immediate native-render cancellation. | Preferred development candidate, subject to gap tests below |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender/commit/3b8cb5d047408a1cc0d5430deea6d2d85ec67073) — `3b8cb5d047408a1cc0d5430deea6d2d85ec67073` | Broad creative/reference ecosystem. README exposes general Python execution and unauthenticated/unencrypted remote access; current license is GPL-3.0-or-later from 2.4.0, older <=2.3.4 MIT. Additional generation/providers are outside our approved scope. | Alternative for later evaluation; no evidence here certifies our durable queue/cancel contract |
| [gongfan99/blender-render-mcp](https://github.com/gongfan99/blender-render-mcp/commit/8463cfc5fa106322770d6cae7849a6101b7eaa2c) — `8463cfc5fa106322770d6cae7849a6101b7eaa2c` | README describes container/background render jobs and status, not Template editing. Job state is process-local and lost on restart; input/output limits and NVIDIA/OpenGL assumptions add constraints for the observed M1 host. | Do not choose for the first local editable Template workflow |

This is a targeted three-candidate comparison, not an exhaustive ecosystem ranking. Source revisions record the observed upstream heads; no star/popularity metric is used as production evidence. Upstream documentation/README claims are not local test results.

## Reviewed primary evidence

For djeada, the following main-branch files were read and checked again at the pinned commit; their fetched content matched:

- [README](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/README.md): stdio MCP server, authenticated Blender bridge, setup scripts that must not be run in this research step.
- [Package metadata](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/pyproject.toml): declared version, Python range, dependencies and license.
- [Compatibility](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/docs/compatibility.md): Linux integration matrix for Blender 3.6.23/4.5.3/5.0.0 and Windows 4.5.3 setup/query coverage. macOS support is expected and requires manual release checks; this does **not** verify our M1 machine, current Blender releases or every Windows GPU.
- [Tool reference](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/docs/tools.md) and [policy/recovery](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/docs/policy.md): typed calls, explicit policies, structured errors and uncertain-outcome handling.
- [Architecture](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/docs/architecture.md) and [job implementation](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/addon/jobs.py): in-memory async script jobs, cooperative cancellation and bounded retained history. Job status is not durable project authority.
- [Project source](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/addon/project.py): open uses `load_ui=False, use_scripts=False`; saving the active path can still overwrite it even with overwrite=false. Client-side no-overwrite guards remain necessary.
- [Rendering source](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/addon/rendering.py) and [render tool definitions](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/src/blender_mcp_server/tools/rendering.py): native render operator calls block, engine aliases require runtime verification, restricted output policy disables compositing.

Alternative evidence: [ahujasid README](https://github.com/ahujasid/mcp-for-blender/blob/3b8cb5d047408a1cc0d5430deea6d2d85ec67073/README.md) (project now uses mcp-for-blender; the older blender-mcp URL did not yield file content through the connector), and [gongfan99 README](https://github.com/gongfan99/blender-render-mcp/blob/8463cfc5fa106322770d6cae7849a6101b7eaa2c/README.md). Their README review is narrower than the preferred candidate's selected-source review; neither alternative is certified by exclusion.

## Capability mapping and blocking gaps

| StockVideoStudio need | Candidate interface / proposed handling | Gate or gap |
| --- | --- | --- |
| Discover server/scene identity | `blender_status`, `blender_project_get_info`, `blender_scene_get_info`; verify schemas, protocol, effective policy, Blender build, generation and canonical path | Use bridge only; reject unknown/mismatched identity or policy. A successful main-thread status may itself be unavailable during native render |
| Copy/open Template safely | Python copies verified dependencies to a unique project revision; `blender_project_open` loads only that copy | Validate all paths/dependencies first. Dirty true or unknown blocks project switching; never pass discard_changes=true automatically; embedded scripts remain disabled |
| Adjust scene and animation | Allowlisted typed object/material/camera/light/timeline/keyframe tools and bounded `blender_scene_execute_batch` | Ordered batch edits are not atomic: successful early edits persist if a later step fails. Reconcile before retry; advanced Template techniques may require separately approved scripts |
| Save a revision | Explicit absent output path to `blender_project_save` | Never no-argument save, same-path save, overwrite=true or revert. Guard race/collision and verify saved bytes/hash afterward; do not claim remote save is an atomic exclusive filesystem create |
| Still Preview | `blender_render_still` using actual approved camera/settings, unique output namespace | View captures are supplemental diagnostics, not camera-render approval evidence. Validate resolution/settings and saved image independently |
| Motion Preview and final 4K | Prefer bounded per-frame MCP render requests and existing frame inventory; encode/validate with existing FFmpeg/FFprobe | Native render is synchronous. Full unattended job/progress/hard cancellation contract is not established. Determine whether a dedicated bridge extension is needed before enabling long runs |
| Cancel/status/recover | Async Python `blender_job_*` is available for script jobs; maintain durable local attempt IDs and uncertain outcomes | Cancelling MCP request or script job is not proof native rendering stopped. Do not mark cancelled or start next member until termination/session evidence is reconciled; no force-kill/CLI fallback |
| Compositing and File Output safety | Restricted bridge policy disables compositing | Potential visual mismatch for Tunnel glow/compositing. Block affected Templates, or design/review an upstream/add-on extension that validates node outputs while preserving compositing; never disable restrictions or silently change the intended image |
| Script-based procedural techniques | Prefer typed tools; future reviewed file-script capability with exact script hash/arguments and approved roots | Default deny Python/inline/recipes. New scripts need separate authorization. Upstream script import guards are not a sandbox; AST checks alone are not a security boundary |
| HD and metadata | Existing conversion/review/packaging services, independent of Blender transport | HD exclusively from validated encoded 4K; retain human delivery review, sequential Title/Keywords decisions and Manual Upload |

A protocol generation is not necessarily a globally unique identity across restarts. Combine a locally tracked connection epoch with bridge generation, tool/build/policy identity, active project path/hash, durable run/attempt ID and verified output evidence. If that combination cannot distinguish the session, stop and require reconciliation. No upstream tool is assumed to implement exactly-once execution or client idempotency keys.

## Proposed adapter boundary (not code)

`stock-video-studio → existing Workflow/Scene/Delivery guards → BlenderMcpAdapter → McpClientTransport → pinned stdio MCP server → authenticated local bridge → authorized scene copy`.

The Python application's interface must be usable by the future persistent worker; a chat-only tool invocation is not the transport implementation. Use a transport interface with a no-network fake for fixture tests and a separately authorized MCP SDK implementation later. Prefer the maintained SDK over a hand-written MCP protocol. Its dependencies are not installed by this plan. Importing/constructing inspection objects must not start a server, socket or Blender; real startup requires explicit configured run scope, already-installed binaries/packages and no implicit uvx/package download.

Suggested responsibilities and integration seams:

1. `mcp_transport` (proposed): discovery, schema checks, tool calls, response normalization, deadlines, response-size bounds and connection epochs. Normalize text JSON and structuredContent; reject isError, malformed/mismatched results and unsupported protocol. Never store raw tokens or credentials in logs/evidence.
2. `blender_mcp` (proposed): capability matrix, exact server/add-on/policy identity, project/session verification, approved tool/argument allowlists, no-overwrite output checks, reviewed-script bindings and mutation intent/result reconciliation. Treat all external results/text as untrusted data, never approval.
3. Existing `blender.py`, `templates.py`, `scenes.py`: introduce an injected backend contract covering capability/intake inspection, construct, save, still/smoke and motion operations. Existing runner identity hashes and process reports cannot be reused as MCP proof. Keep historical subprocess implementation/tests intact but disable public real production dispatch to it; no silent fallback.
4. Existing `delivery.py`: replace the Blender part of `DeliveryBackend.identity/render_frame` through dependency injection; retain encode/convert/probe logic, native 4K proof, verified frame map, leases and approvals. Existing `FrameRunner` PID/kill semantics must not be carried over to a remote/native render as if equivalent.
5. Existing Workflow/repository remains job/approval authority. Persist intent before send and result/verified artifact after completion using existing guards; do not hold SQLite writer transactions over network/render waits. Heartbeat the local job independently, but do not treat successful heartbeat as proof Blender is responsive.
6. Existing `batches.py` `run_one` remains a one-job dispatcher. The persistent pass-limited runner, still approval gate and later batch scheduling are separate follow-on tasks, not delivered by the MCP adapter. Preserve cancellation and restore review policies.

Initial local policy proposal: stdio server with loopback bridge; protocol 2; bridge transport only; explicit approved attempt/input roots and minimal commands; deny Python/inline code, unreviewed recipes, headless tools, exports, deletion/revert and overwrite operations. Reject alternate transports even if the upstream supports them. Roots derive from the detected workspace/active attempt, never hardcoded Mac/Windows paths. Separate read-only copied inputs and absent outputs at the service layer because upstream output_roots are not a complete immutable-master policy. Exact policy/tool/schema digests become capability evidence. Tokens stay in external private configuration; this report includes no usable endpoint/token configuration.

## Development sequence and deliverables

1. **Contract fixtures first:** define backend/transport interfaces and a minimal pinned schema fixture set (with source/hash/license provenance), canonical requests/responses and capability/error taxonomy. Keep tests standard-library unittest and fake transport; do not import upstream runtime or require mcp/jsonschema/Blender.
2. **Read-only adapter contract:** implement identity/inspection response parsing, capability checks and policy/path/error enforcement with no real transport startup. Add CLI readiness that clearly distinguishes not-configured, fixture-only and real-verified; avoid returning production_ready from fixture evidence.
3. **Guarded scene integration:** injected Template/Scene backend, unique save targets, still Preview evidence, hash-bound still approvals and manual-edit invalidation. Extend capabilities only after exact real schema/source review; no arbitrary Python wrapper around the old CLI worker.
4. **Render integration and decision:** MCP frame backend, durable send/uncertainty reconciliation, progress/cancel semantics and compositing safety. If upstream cannot meet the contracts, specify a small reviewed bridge extension and tests; leave affected capabilities blocked rather than weakening gates. Adapter completion alone does not release unattended rendering.
5. **Offline integration acceptance:** use fake responses through real services to verify unchanged guard behavior, render gates, conversion lineage and Manual Upload; retain historical tests without claiming they certify MCP. Proposed tests below require implementation, not execution during research.
6. **Later authorized setup/real acceptance:** select exact host/Blender/server/add-on versions, provision dependencies separately, then read-only handshake/scene inspection. Subsequent separately authorized copy/still/motion/frame/cancel/reconnect tests precede one full Tunnel and ten-member endurance run. Record macOS/Windows results separately. No installation scripts or latest-version auto-updates are authorized here.

## Planned tests (not executed)

| ID | Fixture/behavior and required result |
| --- | --- |
| M01 | Import/create adapter with fake transport; assert zero package install, process launch, socket use, Blender CLI fallback or global config writes |
| M02 | Version/protocol/schema/policy mismatch, missing tool and bridge/headless confusion fail closed; fixture identity cannot certify real Blender |
| M03 | Text JSON vs structured success, isError, malformed/oversized response, unexpected field/path/job ID and lost reply normalize safely with redacted evidence |
| M04 | Path traversal, symlink/junction escape, case collision, same-file/inode, existing save/backup/render paths and mid-operation collision reject without original-byte changes |
| M05 | Wrong/dirty/unknown active scene, changed project hash or generation/restart invalidates dispatch; open acknowledges the expected copy; no automatic discard/revert or embedded script execution |
| M06 | Missing reference/plan/still/motion/budget approval blocks the relevant stage; partial list approvals never release unrelated members |
| M07 | Mutation failure after step 2 of a typed batch retains partial state/evidence; no automatic full-batch replay or false rollback claim |
| M08 | Distinguish not-started queue timeout from started/unknown mutation; crash before send, after send and after output/DB commit reconciles without duplicate render/save |
| M09 | Native render outlives deadline/cancel; local heartbeat continues but job stays uncertain/cancel-pending until verified safe; no next scene opens into the active render |
| M10 | Output hash/settings/frame index/dimensions mismatch fails; valid cached frames reused only for matching keys; corrupt/missing frames receive new paths; N+1 excluded |
| M11 | Compositor-dependent Template under restrictive policy remains blocked; settings must not silently disable glow or File Output protection to pass inspection |
| M12 | Source 4K absent/invalid blocks HD; conversion consumes encoded 4K hash only; pending delivery review blocks export; metadata approvals remain per animation; no upload/SFTP/network publication |
| M13 | Async job list lost/pruned on restart is not interpreted as failure/completion; connection epoch + scene/output evidence needed before retry |
| M14 | Concurrency, two adapter instances and manual external editing cannot bypass the existing one-worker lease/exact-job guard; cancellation and restored backup never auto-resume |

Proposed fixture files: tests/test_mcp_transport.py, tests/test_blender_mcp.py and MCP-focused Scene/Delivery/Workflow integration cases. These filenames are a plan, not created test files. Map M04–M14 to batch B01–B10 and existing T01/T06/T09/T11 checks. Real tests must additionally verify render cancellation behavior, autoexec prevention, compositing fidelity, save collisions and repeated file loads on the actual Blender build; mocks cannot certify these.

## Decision status and next action

Implementation update: steps 1–4 are delivered as [contracts, read-only SDK capture and typed guarded Scene/still fixture integration](blender-mcp-contracts.md), with 19 Step 1, 11 Step 2, 4 Step 3 and 8 Step 4 focused tests. [Project-local bridge runtime](blender-bridge-runtime.md) source and five offline protocol tests are also implemented. The connected MCP for Blender 2.4.0/addon protocol 17 passes read-only inspection but does not implement the typed Step 4 tools, and the new extension is not installed/configured/started. Broad execute-code remains excluded and production readiness remains false. The research-era M01–M14 table remains broader acceptance; real bridge mutation/cancel/reconnect and render acceptance remain pending.

MCP for Blender 2.4.0/protocol 17 is the observed read-only target on the Windows host; this supersedes treating the earlier djeada candidate as selected. The application now has the accepted read-only SDK transport and exact schema evidence. The small typed `stock-video-studio-blender-bridge` now has project-local source and offline protocol evidence; its build/install/configuration and real copy/save/still/cancel/reconnect acceptance remain the next bounded scope. Final/motion render integration remains later and separately authorized. No unattended operation or Git commit/push is implied.
