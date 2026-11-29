---
name: stock-video-renderer
description: Coordinate StockVideoStudio Preview requests, producer handoff and existing-media validation through stock-video-studio. Track actual tool/scene prerequisites; Phase 5 adds bounded final rendering, resource authorization and verified frame resume.
---

## Project routing

Read the [Skill routing map](../../../docs/skill-routing.md). `stock-video-studio` remains the only entry point; this core Skill retains its existing responsibility and approval boundaries. Select one primary technical reference for each needed concern. Consult secondary references only for a named gap/comparison; style references are conditional and reserve references are outside the default MVP route. No auxiliary Skill claims jobs or creates approvals. MCP-only and Manual Upload through the website one file at a time, **no CSV**, remain mandatory.


# Stock video renderer

**Current Blender transport: MCP required.** Read [Blender MCP decision](../../../docs/blender-mcp.md). The adapter is not implemented and no Blender MCP tool/server is selected or connected. Existing CLI production recipes below are historical; do not run their Blender processes or bypass service guards by calling MCP mutations independently. Missing MCP blocks Blender work with no CLI/UI fallback. This decision authorizes no installation, connection, Blender launch or production; Manual Upload remains unchanged.


Read AGENTS.md and [Phase 4 contracts](../../../docs/phase-4-previews.md). Return requests/evidence through stock-video-studio; do not independently claim work, approve results, install tools or start final rendering.

Phase 3 Blender production is deferred by the user. Preview generation therefore remains a producer handoff: no actual Scene means wait, without fabricating a Scene, image or video. Existing-media packaging still requires a registered successful scene dependency and the current presentation. Fixture jobs/profiles are never actual Blender/stock-quality evidence.

Use an explicitly selected, human-approved metric profile and Preview round. Explain 320x180 metric/video limits, separate native review still, exact FPS/frame count and producer-declared render conditions. A loop supplies N delivered frames and a separate diagnostic N+1; never append N+1 to the encoded clip. Source scene hash, camera/settings and conditions must agree with the request. Record state coverage honestly; unknown coverage is assigned to human review, and known nonperiodic state is a blocking technical failure.

The media inspector uses existing FFprobe/FFmpeg to read/count/timestamp and fully decode all video frames into new files with overwrite disabled. Missing tools mean blocked validation, not automatic downloads or an invented success. Preserve originals, failed attempts, request/process logs and approved older rounds. Copy supplied media only inside the workspace guards; external import/migration needs separately authorized intake.

Hand the actual video, native still, Reference and validation packet to stock-video-validator/user. Neither a zero process exit nor metrics approve content. When the exact human review is recorded, the guarded service can finish the Preview job. Cancellation and retry go through the existing job services; do not infer process death from lease expiration or automatically resume cancelled work.

For Phase 5 read [delivery contracts](../../../docs/phase-5-render-delivery.md). Select the versioned native/HD profile, run the bounded sample and present the exact resource packet for human authorization before render. Run only the selected guarded job; reuse verified same-key frames, retain failed attempts and encode only 1..N into fresh outputs. Technical full decode pauses for human final-video/color/loop review. Route approved native output to stock-video-converter. An approved Preview does not approve budgets, final appearance, metadata or uploads. Actual Blender work remains postponed; do not fabricate inputs or reviews.
