# Offline MCP contract fixture

`project-tools-v001.json` is an original StockVideoStudio-authored restricted
contract subset based on the pinned project tool signatures in
[djeada project.py](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/src/blender_mcp_server/tools/project.py).
The upstream license is [MIT](https://github.com/djeada/blender-mcp-server/blob/bdab41ed9571e23a83771fcd1dd674039ec9e51c/LICENSE).
No upstream source code/descriptions or real media are copied. The fixture's
SHA-256 is pinned in test_mcp_transport.py; update it deliberately if the fixture
changes, preserving version/source provenance.

These are **synthetic schemas and responses**, not captured `tools/list` output
and not a full MCP protocol implementation. The subset deliberately requires an
explicit bridge, absent-path save intent and no discard/overwrite. The fake
matches exact requests; it does not implement JSON Schema validation, enforce
workspace/approval guards, parse tool success or run these operations.

The internal request ID/connection epoch are local correlation fields. They are
not claimed upstream MCP tool parameters or durable server idempotency keys.
Response examples exercise raw payload preservation only. Actual schema capture,
tool result normalization, policy/session checks and guarded dispatch are later
steps. Fixtures must never certify a real server, scene or production readiness.

`mcp-for-blender-readonly-v001.json` is the Step 2 restricted read-only subset
for MCP for Blender server 2.4.0 / addon protocol 17. Its provenance is pinned
to official repository revision
`3b8cb5d047408a1cc0d5430deea6d2d85ec67073`. It contains only
StockVideoStudio-authored schemas for `get_addon_status` and `get_scene_info`;
it is not captured SDK discovery and does not enable `execute_code`, mutation,
save, render, generation or any production operation.

`mcp-for-blender-readonly-v002.json` preserves the same source/version/license
pin but records the canonical `inputSchema` values observed by the Step 3 SDK
`list_tools` call for those two tools. Its replies remain synthetic and its
hash is pinned by `test_blender_mcp.py`. The full observed tool list and live
replies are not stored in the fixture; real inspection remains explicit and
always reports `observed-unverified` / `production_ready=false`.

`svs-blender-bridge-v001.json` is the Step 4 StockVideoStudio-authored typed
contract for Scene inspection, unique construct/save and bounded Preview still.
It is not an observed server schema and no bridge implementation is installed.
The currently connected MCP for Blender server does not satisfy it. The fixture
exists only to test service/path/hash/job/approval guards without falling back
to broad execute-code, Blender CLI or UI automation.
