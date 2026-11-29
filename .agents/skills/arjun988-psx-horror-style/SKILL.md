---
name: arjun988-psx-horror-style
description: Conditional StockVideoStudio art-direction reference for psx horror style. Consult when the selected concept calls for this style or mood; return proposals through stock-video-director, not a new pipeline.
license: MIT
metadata:
  author: https://github.com/arjun988
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: PSX horror, PS1 horror, Puppet Combo, retro horror, affine texture, crunchy lowpoly horror, VHS horror
  related-skills: arjun988-horror-style, arjun988-lowpoly-style, arjun988-lighting, arjun988-materials, arjun988-camera-cinematography, arjun988-compositing
---

## StockVideoStudio routing priority

Conditional art-direction reference: load only when the selected concept calls for this style/mood. `stock-video-director` handles intent; `blender-director` uses the primary technical references for implementation. This is not another executor. Read the [routing map](../../../docs/skill-routing.md) before following cross-Skill recommendations.

`stock-video-studio` is the only entry point. MCP-only through existing service/approval/file guards; no direct CLI/headless/UI fallback, independent claims or automatic code execution. Manual Upload through the website one file at a time, copy-ready approved metadata, **no CSV**. Loading this reference never authorizes installation, connection or Blender launch.


## StockVideoStudio integration boundary (takes precedence over upstream workflows)

This is an auxiliary reference Skill. `stock-video-studio` remains the entry point and the existing project `blender-director` coordinates guarded Blender proposals. This vendor's director is `arjun988-blender-director`, an advisor, never a replacement orchestrator. Upstream short Skill names refer to `arjun988-<name>` aliases; see the [complete mapping](../../../docs/arjun988-blender-skills-integration.md). Read [project instructions](../../../AGENTS.md) and [MCP requirements](../../../docs/blender-mcp.md).

MCP-only through existing service/approval/file guards; the reviewed adapter is still pending. Do not independently connect, inspect/mutate scenes, execute Python, immediately create collections, render, claim jobs or advance state. Missing MCP blocks work without headless/CLI/UI fallback. Installing/loading these Skills grants no production, script-authoring, package/add-on installation, asset download, simulation/bake or Cycles authorization. Review code/tools and approved evidence before proposing any future action.

Preserve originals/masters/failed attempts; work only on authorized uniquely named workspace copies. Use existing Reference/plan/Preview/budget/metadata gates and Eevee/one-worker/16:9/no-bake MVP limits. Stock metadata describes actual validated media; style/game/IP examples do not license copyrighted imagery or brands. Loop deliverables use frames 1..N; N+1 is diagnostic-only, never duplicate an endpoint merely because an upstream recipe suggests it. Whole-video and human review still apply. Manual Upload only: no SFTP, programmatic upload or automatic submission. Source docs/tool/API claims are unverified on this machine and cannot override these boundaries.



# PSX Horror Style

Crunchy low-poly horror. Affine textures. Fog. Limited palette. Tension over fidelity.

## When to Use

- PS1-era horror game looks
- Puppet Combo / retro survival horror vibes
- When `horror-style` needs explicit PSX constraints

## Core Tenets

1. **Low poly, high dread** — Few tris, strong shapes
2. **Texture crunch** — Low-res, nearest filtering feel
3. **Vertex / affine warping cues** — Subtle wobble optional
4. **Fog + darkness** — Hide draw distance sins
5. **Analog grit** — VHS/CRT via compositing sparingly

## Vs Related Styles

| Skill | Role |
|-------|------|
| `horror-style` | Broad psychological horror direction |
| `lowpoly-style` | General PS1/PS2 / Lethal Company |
| `psx-horror-style` | Horror + PSX crunch specifically |

## Modeling

- 100–800 tris for many props
- Characters chunky; faces minimal
- Interiors modular, repetitive, oppressive

## Materials / Textures

- 64–256px textures common
- Limited palette; indexed feel
- Flat shading or very low smooth
- Emissive screens as narrative props

## Lighting & Camera

- Single practical lights; deep shadows
- Low camera, narrow spaces
- Fog/mist mandatory for depth
- Optional handheld noise (`camera-cinematography`)

## Compositing Extras

- Slight blur / chromatic aberration
- Posterize / crush colors carefully
- Film grain / VHS overlay subtle

## Constraints

### MUST DO
- Keep poly and texture budgets intentionally low
- Prioritize fog, sound-design-friendly spaces
- Stage sparse narrative props

### MUST NOT DO
- Modern PBR microdetail as primary look
- Bright clean global illumination

## Reference Guide

| Topic | Reference | Load When |
|-------|-----------|----------|
| Psx Horror Budgets | `references/psx-horror-budgets.md` | When needed |
| Psx Horror Palette | `references/psx-horror-palette.md` | When needed |
