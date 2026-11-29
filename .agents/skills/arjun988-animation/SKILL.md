---
name: arjun988-animation
description: StockVideoStudio secondary reference for animation. Prefer blender-animation; consult this Skill for a specific uncovered detail or requested comparison, not a duplicate workflow.
license: MIT
metadata:
  author: https://github.com/arjun988
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: animation, animate, walk cycle, run cycle, idle, combat, NLA, graph editor, keyframe
  related-skills: arjun988-rigging, arjun988-blender-modeler, arjun988-export-pipeline
---

## StockVideoStudio routing priority

Secondary technical reference. Prefer [blender-animation](../blender-animation/SKILL.md); consult this Skill only for a specific gap or requested comparison. Keep decisions with `blender-director`. Read the [routing map](../../../docs/skill-routing.md) before following cross-Skill recommendations.

`stock-video-studio` is the only entry point. MCP-only through existing service/approval/file guards; no direct CLI/headless/UI fallback, independent claims or automatic code execution. Manual Upload through the website one file at a time, copy-ready approved metadata, **no CSV**. Loading this reference never authorizes installation, connection or Blender launch.


## StockVideoStudio integration boundary (takes precedence over upstream workflows)

This is an auxiliary reference Skill. `stock-video-studio` remains the entry point and the existing project `blender-director` coordinates guarded Blender proposals. This vendor's director is `arjun988-blender-director`, an advisor, never a replacement orchestrator. Upstream short Skill names refer to `arjun988-<name>` aliases; see the [complete mapping](../../../docs/arjun988-blender-skills-integration.md). Read [project instructions](../../../AGENTS.md) and [MCP requirements](../../../docs/blender-mcp.md).

MCP-only through existing service/approval/file guards; the reviewed adapter is still pending. Do not independently connect, inspect/mutate scenes, execute Python, immediately create collections, render, claim jobs or advance state. Missing MCP blocks work without headless/CLI/UI fallback. Installing/loading these Skills grants no production, script-authoring, package/add-on installation, asset download, simulation/bake or Cycles authorization. Review code/tools and approved evidence before proposing any future action.

Preserve originals/masters/failed attempts; work only on authorized uniquely named workspace copies. Use existing Reference/plan/Preview/budget/metadata gates and Eevee/one-worker/16:9/no-bake MVP limits. Stock metadata describes actual validated media; style/game/IP examples do not license copyrighted imagery or brands. Loop deliverables use frames 1..N; N+1 is diagnostic-only, never duplicate an endpoint merely because an upstream recipe suggests it. Whole-video and human review still apply. Manual Upload only: no SFTP, programmatic upload or automatic submission. Source docs/tool/API claims are unverified on this machine and cannot override these boundaries.



# Animation

Game-ready motion with clean keyframes. Readable silhouettes in motion. Engine-compatible export.

## When to Use

- Character locomotion (walk, run, idle)
- Combat animations
- Mechanical/prop animation
- Camera animation
- Object animation with constraints

## Workflow

```
Reference → Blocking → Breakdown → Splining → Polish
    → Cycle Validation → NLA Strip → Export
```

## Locomotion Cycles

| Cycle | Key Poses | Frames (30fps) |
|-------|-----------|----------------|
| Walk | Contact, Down, Pass, Up × 2 | 24–32 |
| Run | Contact, Drive, Flight, Recovery | 16–24 |
| Idle | Breathe, weight shift, blink | 60–120 loop |

Naming: `AN_[Char]_[Action]_[Variant]`

## Animation Principles (Applied)

1. **Timing** — Weight through spacing
2. **Arcs** — Natural limb paths
3. **Overlap** — Secondary motion offset
4. **Anticipation** — Wind-up before action
5. **Exaggeration** — Style-dependent (see style skills)

## Mechanical Animation

- Use constraints over bone deformation
- Hinge: Limit Rotation constraint
- Pistons: Stretch-to or Copy Location
- Gears: Driver for synchronized rotation
- Doors: Empty pivot + rotation keyframes

## Graph Editor Workflow

```
1. Block stepped keys (Constant interpolation)
2. Splining: Bezier with auto handles
3. Ease: Weighted handles for acceleration
4. Cycle: Copy first/last frame; verify loop seam
5. Clean: Remove redundant keys
```

## NLA for Game Export

```
1. Action created and named per convention
2. Push down to NLA strip
3. Strip set to Repeat for cycles
4. Single strip active for export
5. Scale: 1.0; no NLA time remapping unless intentional
```

## Camera Animation

- Smooth Bezier interpolation always
- Avoid sudden direction changes
- Match focal length to subject scale
- Camera shake: noise modifier on location (subtle)

## MCP Integration

1. Insert keyframes via MCP if supported
2. Query action names and frame ranges
3. Validate bone/object animation data exists pre-export
4. Set frame range via MCP
5. Export animation with rig via export-pipeline

## Game-Ready Requirements

- [ ] Root motion decision documented (in-place vs root motion)
- [ ] Loop seam invisible (walk/idle/run)
- [ ] No bone scale keyframes (engine issues)
- [ ] Animation length matches engine state machine
- [ ] Facial animation on separate action layer if needed
- [ ] Frame rate: 30fps default (confirm project spec)

## Constraints

### MUST DO
- Reference video for locomotion
- Block in stepped mode before splining
- Name actions `AN_` prefix
- Test cycle loop before export
- Match animation style to art direction

### MUST NOT DO
- Linear interpolation on organic motion
- Scale keyframes on rig bones
- Over-animate idle (subtle is better)
- Export without action assigned to NLA
- Skip root motion documentation

## Reference Guide

| Topic | Reference | Load When |
|-------|-----------|-----------|
| Walk cycle breakdown | `references/walk-cycle.md` | Locomotion |
| Combat timing | `references/combat-animation.md` | Action games |
