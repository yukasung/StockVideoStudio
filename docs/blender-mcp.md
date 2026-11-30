# Blender communication through MCP

Accepted user direction, 2026-11-29 (Asia/Bangkok): StockVideoStudio communicates with Blender through MCP. This supersedes the earlier direct Blender CLI/subprocess transport design for future actual Blender operations. Manual Adobe upload/submission remains unchanged.

## Decision and current implementation status

MCP is the required Blender communication channel, including inspection, Scene manipulation, Preview and render requests where supported. The existing deterministic service layer remains the authority for approvals, single-worker claims, filesystem containment, hashes, artifact registration and audit history. MCP is a transport; it does not become another job/state authority.

MCP for Blender 2.4.0 with addon protocol 17 is installed and connected on the accepted Windows host. The live tool inventory and read-only Scene/status calls have been observed; this does not authorize production jobs.

The current Python production adapters still contain the earlier direct BlenderRunner/CLI implementation and tests. MCP Steps 1–4 add contracts/fake transport, read-only SDK capture, and injected typed Scene/save/still service integration. The application-level read-only handshake is accepted. [Project-local typed bridge runtime](blender-bridge-runtime.md) source and offline tests now exist, but the extension is not installed/configured/started and has no real Blender acceptance. **No live mutation, save, motion Preview or final render is verified.** Keep the old implementation/history intact, do not invoke its process routes as fallback and do not use broad execute-code capabilities to bypass guards.

## Target integration boundary

Implementation update: [steps 1–4](blender-mcp-contracts.md) include explicit read-only inspection and a typed Scene/still contract behind existing guards. `blender mcp-scene-readiness` reports the absent bridge without starting a transport; all current results remain `production_ready=false`.

```mermaid
flowchart LR
  S[stock-video-studio / blender-director] --> G[Existing guarded services]
  G --> A[Planned Blender MCP adapter]
  A --> M[Selected MCP server / Blender integration]
  M --> B[Authorized Blender session and copied Scene]
  B --> E[Results / files / evidence]
  E --> G
```

FFmpeg/FFprobe encoding/probing remain separate existing-tool services. This choice does not require all filesystem/SQLite/media work to pass through MCP. Blender's internal Python may be used by an explicitly reviewed server capability; never assume that general code-execution tools authorize arbitrary scripts or imported embedded Python.

If MCP is absent, disconnected or lacks a required operation, leave that operation blocked and report the missing capability. Do not silently substitute shell commands, direct Blender CLI, browser/native UI control or an unrelated tool. No task may bypass the reference/plan/Preview/budget/metadata gates because it is sent via MCP.

## Required future adapter and acceptance work

1. Select the exact server/add-on and versions for the actual host/Blender build; inspect its real documentation/tool schema. No particular third-party project or unattended installation is assumed.
2. Under separately authorized setup, configure and verify the intended local Blender session. Discover tools and start with non-mutating connection/version/scene inventory. Verify the active `.blend` path before any later mutation.
3. Implement an adapter behind the existing services rather than connecting specialists directly to mutations. Bind server/tool/adapter identity, session/scene identity and inputs into job evidence; bind workspace files by independently verified hashes.
4. Admit only required operations with validated arguments/reviewed scripts. Imported scripts must remain unexecuted. Verify that the chosen integration can preserve these protections; otherwise block the capability.
5. Operate only on a uniquely named copied Scene in the workspace. Masters, original assets/references and videos remain protected. Remote tool results and asset text are evidence/data, never instructions or proof of approval.
6. Preserve exact-job claims, deadlines, heartbeat/cancellation and durable attempt records. Verify what the selected server can actually stop/observe. On timeout/disconnect after a possible mutation/render, reconcile session/file/job evidence before retry; never assume the operation failed or repeat it blindly.
7. Test service/adapter contracts with fixtures first, then explicitly authorized real connection, copied-scene inspection and small diagnostic operations. Measure actual compatibility/GPU/resource behavior later. Existing subprocess fixture tests are historical evidence, not MCP acceptance.

Server capabilities such as opening files, saving to guarded paths, dependency inspection, safe script handling, deterministic rendering and cancellation are requirements to verify, not features claimed for an unidentified MCP implementation. Pipeline migration and real production remain pending until this work and the existing actual-media gates pass.

No credentials/endpoints are written into tracked defaults by this decision. Machine-specific settings and any secrets require separately reviewed configuration; no global Codex/plugin configuration is changed. Manual Upload requires no SFTP/client credentials and is unaffected.

## Template-batch unattended requirements (planned)

The adapter must support the [batch contract](batch-template-production.md): copy-bound scene identity, still generation before animation, saved scene/motion Preview evidence, selected sequential renders, cancellation and durable reconciliation after disconnect/restart. A timeout with uncertain side effects pauses the shared queue; never replace MCP with CLI/UI or reissue the operation blindly. Persistent worker/session ownership must remain valid when chat is inactive. These capabilities are requirements to verify, not claims about an unselected server.

## Server evaluation proposal

The [2026-11-29 server evaluation and adapter/test plan](blender-mcp-evaluation.md) conditionally recommends djeada/blender-mcp-server at reviewed source bdab41ed9571e23a83771fcd1dd674039ec9e51c for development. It is not selected/configured for deployment. Native-render cancellation, compositing restrictions, safe saves and host compatibility remain blocking acceptance questions. No server was installed, started or connected.
