---
name: arjun988-texture-workflow
description: StockVideoStudio secondary reference for texture workflow. Prefer blender-texturing; consult this Skill for a specific uncovered detail or requested comparison, not a duplicate workflow.
license: MIT
metadata:
  author: https://github.com/arjun988
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: texture, bake, normal map, AO, curvature, roughness, metallic, height, atlas, decal, emission
  related-skills: arjun988-uv-workflow, arjun988-materials, arjun988-asset-optimization
---

## StockVideoStudio routing priority

Secondary technical reference. Prefer [blender-texturing](../blender-texturing/SKILL.md); consult this Skill only for a specific gap or requested comparison. Keep decisions with `blender-director`. Read the [routing map](../../../docs/skill-routing.md) before following cross-Skill recommendations.

`stock-video-studio` is the only entry point. MCP-only through existing service/approval/file guards; no direct CLI/headless/UI fallback, independent claims or automatic code execution. Manual Upload through the website one file at a time, copy-ready approved metadata, **no CSV**. Loading this reference never authorizes installation, connection or Blender launch.


## StockVideoStudio integration boundary (takes precedence over upstream workflows)

This is an auxiliary reference Skill. `stock-video-studio` remains the entry point and the existing project `blender-director` coordinates guarded Blender proposals. This vendor's director is `arjun988-blender-director`, an advisor, never a replacement orchestrator. Upstream short Skill names refer to `arjun988-<name>` aliases; see the [complete mapping](../../../docs/arjun988-blender-skills-integration.md). Read [project instructions](../../../AGENTS.md) and [MCP requirements](../../../docs/blender-mcp.md).

MCP-only through existing service/approval/file guards; the reviewed adapter is still pending. Do not independently connect, inspect/mutate scenes, execute Python, immediately create collections, render, claim jobs or advance state. Missing MCP blocks work without headless/CLI/UI fallback. Installing/loading these Skills grants no production, script-authoring, package/add-on installation, asset download, simulation/bake or Cycles authorization. Review code/tools and approved evidence before proposing any future action.

Preserve originals/masters/failed attempts; work only on authorized uniquely named workspace copies. Use existing Reference/plan/Preview/budget/metadata gates and Eevee/one-worker/16:9/no-bake MVP limits. Stock metadata describes actual validated media; style/game/IP examples do not license copyrighted imagery or brands. Loop deliverables use frames 1..N; N+1 is diagnostic-only, never duplicate an endpoint merely because an upstream recipe suggests it. Whole-video and human review still apply. Manual Upload only: no SFTP, programmatic upload or automatic submission. Source docs/tool/API claims are unverified on this machine and cannot override these boundaries.



# Texture Workflow

Bake high-poly detail to efficient texture sets. Optimize memory. Engine-ready outputs.

## When to Use

- Baking sculpt detail to normal maps
- Creating texture atlases for modular kits
- PBR texture set generation
- Decal placement and blending
- Texture memory optimization

## Workflow

```
High/Low Poly Setup → Cage Setup → Bake Maps → Composite
    → Atlas Pack → Engine Format Export → Validation
```

## Standard PBR Texture Set

| Map | Format | Notes |
|-----|--------|-------|
| Base Color | sRGB PNG | No embedded AO |
| Normal | Linear PNG | OpenGL convention unless engine specifies |
| Roughness | Linear PNG | Single channel |
| Metallic | Linear PNG | Single channel |
| AO | Linear PNG | Multiply in shader, not base color |
| Height | Linear PNG | Optional parallax |
| Emission | sRGB PNG | Mask-based |
| ORM Packed | Linear PNG | R=AO, G=Roughness, B=Metallic (Unreal) |

Naming: `T_[Asset]_[Map]` per `../arjun988-references/naming-conventions.md`

## Bake Setup

```
1. Low-poly mesh with UVs (active)
2. High-poly mesh (sculpt or detail) — selected
3. Cage extrusion: 0.01–0.05m (adjust per asset scale)
4. Ray distance: match cage
5. Bake margin: 16px minimum
6. Anti-aliasing: enabled
```

## Maps to Bake

| Map | Source | Priority |
|-----|--------|----------|
| Normal | High→Low | Required |
| AO | High or low (cavity) | Required |
| Curvature | High sculpt | Wear masks |
| Position | High | Optional (blending) |
| Thickness | Subsurface meshes | Characters |

## Texture Atlas Strategy

Modular kits share one atlas:
```
1. All modules UV'd to shared 0–1 or UDIM space
2. Bake each module to atlas regions
3. Trim sheet areas for repeating detail
4. Single material references atlas
5. Document region map for artists
```

## Decals

- Decal mesh projected on surface
- Separate UV channel or atlas region
- Blend via alpha mask
- Limit decal overdraw in engine

## Memory Optimization

| Technique | Savings |
|-----------|---------|
| ORM packing | 3 textures → 1 |
| Shared atlas | N materials → 1 texture |
| Lower res on hidden surfaces | 50%+ memory |
| BC compression in engine | 4:1 or 6:1 |
| Trim sheets | Reuse detail across assets |

## Resolution Guidelines

See `../arjun988-references/polycount-budgets.md` texture section.

## MCP Integration

1. Setup bake objects via MCP
2. Configure bake settings via MCP if supported
3. Export baked images via MCP
4. Assign baked textures to materials via MCP
5. Query texture count and resolution

## Validation Checklist

- [ ] Normal map correct orientation (test in engine)
- [ ] No UV seams visible in bake
- [ ] AO not baked into base color
- [ ] Consistent texel density in final textures
- [ ] Texture resolution within budget
- [ ] Files named per convention
- [ ] sRGB vs Linear correctly assigned

## Constraints

### MUST DO
- Bake high-poly detail before discarding sculpt
- Use cage for clean normal bakes
- Pack ORM for engine efficiency
- Test normal map orientation in target engine
- Document atlas regions for modular kits

### MUST NOT DO
- Bake without cage on complex shapes
- Embed AO in base color (PBR standard)
- Exceed texture budget without LOD justification
- Use inconsistent normal map conventions
- Skip margin in bake settings

## Reference Guide

| Topic | Reference | Load When |
|-------|-----------|-----------|
| Bake troubleshooting | `references/bake-troubleshooting.md` | Bake artifacts |
| ORM packing | `references/orm-packing.md` | Unreal/Unity export |
