---
name: arjun988-hair-groom
description: Hair and fur grooming in Blender using curves, particle hair, geometry nodes, and game hair-card workflows. Use for characters, creatures, and real-time hair cards via MCP.
license: MIT
metadata:
  author: https://github.com/arjun988
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: hair, groom, fur, hair cards, particle hair, curves hair, scalp, bangs, beard, whiskers
  related-skills: arjun988-character-artist, arjun988-creature-artist, arjun988-materials, arjun988-texture-workflow, arjun988-rendering
---

## StockVideoStudio integration boundary (takes precedence over upstream workflows)

This is an auxiliary reference Skill. `stock-video-studio` remains the entry point and the existing project `blender-director` coordinates guarded Blender proposals. This vendor's director is `arjun988-blender-director`, an advisor, never a replacement orchestrator. Upstream short Skill names refer to `arjun988-<name>` aliases; see the [complete mapping](../../../docs/arjun988-blender-skills-integration.md). Read [project instructions](../../../AGENTS.md) and [MCP requirements](../../../docs/blender-mcp.md).

MCP-only through existing service/approval/file guards; the reviewed adapter is still pending. Do not independently connect, inspect/mutate scenes, execute Python, immediately create collections, render, claim jobs or advance state. Missing MCP blocks work without headless/CLI/UI fallback. Installing/loading these Skills grants no production, script-authoring, package/add-on installation, asset download, simulation/bake or Cycles authorization. Review code/tools and approved evidence before proposing any future action.

Preserve originals/masters/failed attempts; work only on authorized uniquely named workspace copies. Use existing Reference/plan/Preview/budget/metadata gates and Eevee/one-worker/16:9/no-bake MVP limits. Stock metadata describes actual validated media; style/game/IP examples do not license copyrighted imagery or brands. Loop deliverables use frames 1..N; N+1 is diagnostic-only, never duplicate an endpoint merely because an upstream recipe suggests it. Whole-video and human review still apply. Manual Upload only: no SFTP, programmatic upload or automatic submission. Source docs/tool/API claims are unverified on this machine and cannot override these boundaries.



# Hair Groom

Believable hair flow. Scalp coverage. Cards for games. Curves/particles for cinematic.

## When to Use

- Character scalp hair, beards, brows
- Creature fur / mane / whiskers
- Game hair-card generation and placement
- Cinematic curve/particle grooms

## Path Decision

```
Target = Game / real-time  → Hair cards (+ optional proxy curves)
Target = Cinematic        → Curves or particle hair + materials
Target = Both             → High groom → bake cards / textures
```

## Workflow (Game Cards)

```
Scalp mesh → Guide curves → Card strips along flow
  → Atlas UVs → Alpha/normal hair texture → LOD cards → Export
```

## Workflow (Cinematic)

```
Scalp → Particle/curve groom → Clump/frizz/noise
  → Hair shader (melanin/roughness) → Render test → Cache if needed
```

## Groom Principles

1. **Flow first** — Primary direction before flyaways
2. **Density hierarchy** — Dense roots, controlled tips
3. **Clumps** — Hair reads as groups, not spaghetti
4. **Silhouette** — Outer shape more important than strand count
5. **Scalp bleed** — Avoid bald patches at hairline

## Card Guidelines

| LOD | Cards (guide) | Notes |
|-----|---------------|-------|
| Hero close-up | 80–200 | Layered shells |
| Standard | 30–80 | Main masses |
| Distant | 8–20 | Cap + few strips |

- Name: `SM_HairCard_[Region]`
- Atlas: `T_Hair_[Name]_RGBA` (alpha in A)
- Prefer opacity clip or hashed for Eevee preview

## Naming

- Guides: `CRV_HairGuide_[Region]`
- Cards: `SM_HairCard_[Region]`
- Collection: `COL_Hair_[Character]`

## Constraints

### MUST DO
- Establish hairline and parting early
- Match card UVs to atlas layout
- Test silhouette from game camera angles

### MUST NOT DO
- Uniform card width everywhere
- Skip root density near scalp
- Over-detail flyaways before primary masses

## Reference Guide

| Topic | Reference | Load When |
|-------|-----------|----------|
| Hair Card Atlas | `references/hair-card-atlas.md` | When needed |
| Groom Flow Regions | `references/groom-flow-regions.md` | When needed |
| Cinematic Vs Game | `references/cinematic-vs-game.md` | When needed |
