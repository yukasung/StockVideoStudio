---
name: stock-video-converter
description: Propose and review StockVideoStudio HD downscales from an approved native render through the guarded Phase 5 service, including source preservation, technical validation and human comparison.
---

## Project routing

Read the [Skill routing map](../../../docs/skill-routing.md). `stock-video-studio` remains the only entry point; this core Skill retains its existing responsibility and approval boundaries. Select one primary technical reference for each needed concern. Consult secondary references only for a named gap/comparison; style references are conditional and reserve references are outside the default MVP route. No auxiliary Skill claims jobs or creates approvals. MCP-only and Manual Upload through the website one file at a time, **no CSV**, remain mandatory.


# Stock video converter

Enter through stock-video-studio and read [delivery contracts](../../../docs/phase-5-render-delivery.md). A request to implement conversion does not approve actual media, install encoders or begin metadata/submission work. Actual Blender work is deferred; fixture evidence is not actual video acceptance.

Use `render convert-request` only for a currently approved Phase 5 native render. Run the resulting job through `render run` with existing configured tools; do not claim/check/finish jobs independently. The source and selected versioned profile must remain hash-bound. HD is a downscale; retain FPS/timing, BT.709 SDR color interpretation and the original native bytes. No upscaling, overwrite, cleanup or implicit quality changes.

Inspect the packet and native original together. Technical full decode, expected properties and color tags do not establish visual fidelity. Ask the human to inspect whole clips, colors/gradients, artifacts, HD comparison and at least three encoded repeats for a loop. Record actual findings against the exact packet binding through `render review`; never fabricate a pass. Latest rejection or changed evidence blocks downstream reuse. Recover only saved genuine approval with `render complete`.

Missing tools or unsupported color conversion means retain attempts and report the blocker. Cancel/resume uses the entry service and requires child stop acknowledgement; do not infer death from an expired lease. Stop after the authorized conversion/review work; Phase 6 and uploads require separate authorization.
