# Project-local typed Blender bridge runtime

Status on 2026-11-30: source, offline protocol tests and ignored host package
`runtime/extensions/stock_video_studio_bridge-0.1.1-v002.zip` are implemented;
the extension is **not installed, enabled, started or configured in Blender** and
no real Scene has been opened, changed, saved or rendered through it. This is
not production acceptance.

## Components

- `blender_extension/stock_video_studio_bridge/` is a Blender 5.3 Extension
  using GPL-3.0-or-later because it imports `bpy`. Registration has no file or
  network I/O. A human must explicitly invoke its Start operator after private
  environment configuration exists.
- `stock_video_studio.blender_bridge_server` is a local MCP SDK 2.3.0 stdio
  server. It exposes exactly `svs_scene_inspect`, `svs_scene_construct` and
  `svs_preview_still` with the Step 4 schemas. It does not expose Python,
  arbitrary file, final-render, delete, revert or upload tools.
- The stdio server communicates with the extension through a token-authenticated
  `127.0.0.1` length-prefixed JSON protocol. The token is read from
  `SVS_BRIDGE_TOKEN`; it is never stored in this repository or returned in
  evidence. `SVS_BRIDGE_PORT` defaults to 9877 and the extension additionally
  uses the private ignored `runtime/private/blender-bridge-session-v001.json`.
  The Start operator creates this file absent-only after the operator selects
  the workspace in Add-on Preferences; neither the token nor file contents are
  printed or tracked.

The MCP server runs outside Blender using the existing project `.venv`. The
extension uses Blender's bundled Python and has no runtime package installer or
third-party dependency. This avoids installing another standalone Python.

## Guards and execution model

The extension independently checks the exact operation field set, UUID/hash
bindings, workspace-relative forward-slash paths, linked-path escapes, current
source bytes, absent outputs, `autoexec=false`, and `overwrite=false`. It opens
`.blend` inputs with scripts disabled and rejects the currently unsupported
drivers, simulations and compositor File Output nodes.

The socket thread never calls Blender data APIs. It queues requests and a
`bpy.app.timers` callback executes one operation at a time on Blender's main
thread. Canonical request content produces an idempotent request key; a
reconnected stdio server can query the in-memory status/result instead of
blindly replaying the operation.

Cancellation is deliberately conservative. A queued request can be certified
stopped. Once Blender work is `started`, cancel only records
`cancel_requested`; it returns `stopped=false`, and a synchronous save/render
may finish as `completed_after_cancel`. Losing the MCP reply is therefore not
proof that Blender stopped. The workflow must retain the job for explicit
reconciliation.

## Acceptance boundary

Offline tests cover canonical/bounded protocol messages, exact MCP schemas,
authentication rejection, duplicate-request reuse, reconnect status, and the
queued-versus-started cancellation distinction. They do not certify Blender
API compatibility, render cancellation, visual output, compositor fidelity,
extension packaging, or persistence across a Blender crash/restart.

The next separately authorized actions are review/build validation, extension
installation/configuration, and bounded real copy/save/still/cancel/reconnect
acceptance on disposable versioned attempt paths. Until those pass,
`blender mcp-scene-readiness` remains `production_ready=false`. Motion/final
render integration remains later scope. Never use the historical direct
Blender CLI or broad `execute_blender_code` as a fallback.

The current v002 package contains only the manifest and four reviewed Python
modules. Its SHA-256 is
`3de8f2cff329f5062344cdcf5828f42ad0ad8954b9a960e159921153ad9d73cd`.
The earlier v001 package is retained and must not be installed in place of
v002; v002 adds UI workspace configuration and absent-only private session
bootstrap without requiring a Blender relaunch with environment variables.
