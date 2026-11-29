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
