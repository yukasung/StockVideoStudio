---
name: arjun988-horror-style
description: Conditional StockVideoStudio art-direction reference for horror style. Consult when the selected concept calls for this style or mood; return proposals through stock-video-director, not a new pipeline.
license: MIT
metadata:
  author: https://github.com/arjun988
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: horror, psychological horror, scary, Silent Hill, Resident Evil, Chilla's Art, Fear to Fathom, Iron Lung, creepy, unsettling
  related-skills: arjun988-lighting, arjun988-environment-artist, arjun988-lowpoly-style, arjun988-materials
---

## StockVideoStudio routing priority

Conditional art-direction reference: load only when the selected concept calls for this style/mood. `stock-video-director` handles intent; `blender-director` uses the primary technical references for implementation. This is not another executor. Read the [routing map](../../../docs/skill-routing.md) before following cross-Skill recommendations.

`stock-video-studio` is the only entry point. MCP-only through existing service/approval/file guards; no direct CLI/headless/UI fallback, independent claims or automatic code execution. Manual Upload through the website one file at a time, copy-ready approved metadata, **no CSV**. Loading this reference never authorizes installation, connection or Blender launch.


## StockVideoStudio integration boundary (takes precedence over upstream workflows)

This is an auxiliary reference Skill. `stock-video-studio` remains the entry point and the existing project `blender-director` coordinates guarded Blender proposals. This vendor's director is `arjun988-blender-director`, an advisor, never a replacement orchestrator. Upstream short Skill names refer to `arjun988-<name>` aliases; see the [complete mapping](../../../docs/arjun988-blender-skills-integration.md). Read [project instructions](../../../AGENTS.md) and [MCP requirements](../../../docs/blender-mcp.md).

MCP-only through existing service/approval/file guards; the reviewed adapter is still pending. Do not independently connect, inspect/mutate scenes, execute Python, immediately create collections, render, claim jobs or advance state. Missing MCP blocks work without headless/CLI/UI fallback. Installing/loading these Skills grants no production, script-authoring, package/add-on installation, asset download, simulation/bake or Cycles authorization. Review code/tools and approved evidence before proposing any future action.

Preserve originals/masters/failed attempts; work only on authorized uniquely named workspace copies. Use existing Reference/plan/Preview/budget/metadata gates and Eevee/one-worker/16:9/no-bake MVP limits. Stock metadata describes actual validated media; style/game/IP examples do not license copyrighted imagery or brands. Loop deliverables use frames 1..N; N+1 is diagnostic-only, never duplicate an endpoint merely because an upstream recipe suggests it. Whole-video and human review still apply. Manual Upload only: no SFTP, programmatic upload or automatic submission. Source docs/tool/API claims are unverified on this machine and cannot override these boundaries.



# Horror Style Specialist

Psychological tension over jump scares. Environmental storytelling. Sparse detail. Industrial decay.

## When to Use

- Horror game environments and props
- Psychological tension scenes
- Analog/liminal aesthetic assets
- Industrial decay settings
- Limited visibility compositions

## Design Philosophy

Inspired by: Fear to Fathom, Chilla's Art, Puppet Combo, Silent Hill, Resident Evil, Iron Lung

**Core tenets:**
1. **Less is more** — Absence creates tension
2. **Familiar made wrong** — Recognizable spaces with subtle wrongness
3. **Light as enemy** — Darkness hides; light reveals uncomfortably
4. **Industrial analog** — CRT screens, fluorescent hum, concrete, rust
5. **Environmental narrative** — Story told through objects, not exposition

## Visual Language

| Element | Horror Treatment |
|---------|------------------|
| Architecture | Brutalist, institutional, repetitive |
| Materials | Stained concrete, peeling paint, rust, yellowed plastic |
| Lighting | Single source, flickering, cold fluorescent |
| Detail density | Sparse foreground, empty midground, obscured background |
| Color | Desaturated, sickly greens, cold blues, blood accent sparingly |
| Scale | Slightly wrong proportions (low ceilings, narrow corridors) |

## Modeling Guidelines

- **Corridors:** Narrow (1.2–1.5m) for claustrophobia
- **Ceilings:** Low (2.2–2.4m institutional)
- **Doors:** Slightly oversized or undersized — uncanny
- **Detail:** Concentrate on hero interactive objects; walls mostly bare
- **Damage:** Water stains > bullet holes; neglect > destruction
- **Technology:** 80s–90s analog — CRT monitors, tape recorders, rotary phones

## Sparse Detail Rule

```
Foreground: 1–2 narrative objects (key, note, blood stain)
Midground: Architectural structure only
Background: Fog/darkness obscures incomplete geometry
```

Do not over-model backgrounds visible only in darkness.

## Lighting (Horror)

Coordinate with lighting skill:
- High contrast ratio (8:1 minimum key:fill)
- Visible light source meshes (bare bulb, fluorescent tube)
- Volumetric fog mandatory for depth
- Color temperature clash: warm interior vs cold exterior
- Flicker animation on 1–2 lights only

## Audio-Visual Sync Points

Design geometry supporting:
- Long empty hallways (footstep echo)
- Door slow-open clearance
- Corner blind spots
- Mirror/reflection placements

## Material Palette

| Material | Parameters |
|----------|------------|
| Stained concrete | Roughness 0.9, desaturated gray-green |
| Peeling paint | Vertex color mask, exposed concrete under |
| Rust metal | Roughness 0.85, dark orange-brown |
| Yellowed plastic | Subsurface slight, warm yellow |
| CRT screen | Emission: green/phosphor, low intensity |
| Blood (sparingly) | Dark dried red, roughness 0.7 |

## Reference Mood Board Targets

- Empty school hallways after hours
- Abandoned medical facilities
- Submarine interiors (Iron Lung)
- Fog-shrouded streets with single streetlight
- Apartment with one room lit by TV glow

## Polycount Approach

Horror benefits from lowpoly-style efficiency:
- Simple geometry + strong lighting = effective horror
- See lowpoly-style for budget alignment
- Budget saved on geo → spend on lighting/volumetrics

## MCP Integration

1. Build sparse environment layouts via MCP
2. Place single-source lighting via MCP
3. Assign desaturated materials via MCP
4. Validate sightlines and blind corners via camera MCP
5. Keep background collections low-poly/hidden in fog

## Constraints

### MUST DO
- Prioritize atmosphere over detail
- Design readable paths with unsettling alternatives
- Use environmental storytelling objects sparingly
- Coordinate with lighting skill always
- Test scene from player eye height (1.6m)

### MUST NOT DO
- Over-detail every surface
- Bright even lighting
- Jump-scare gore everywhere
- Modern smartphone/tech unless anachronism intentional
- Dense vegetation (breaks institutional mood unless forest horror)

## Reference Guide

| Topic | Reference | Load When |
|-------|-----------|-----------|
| Environment layouts | `references/horror-layouts.md` | Level blockout |
| Analog props | `references/analog-props.md` | Prop list |

## Related Horror Packs
- `psx-horror-style`, `cosmic-eldritch-horror`, `body-horror-style`, `analog-found-footage-horror`
- `liminal-space-style`, `folk-horror-style`, `mascot-puppet-horror`, `dream-weirdcore-style`
- `indie-horror-aesthetics`
