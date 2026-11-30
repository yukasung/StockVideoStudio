# StockVideoStudio Skill routing

Accepted organization update, 2026-11-29. All **131 Skills remain in their existing locations**; none are removed or renamed. This document and the [complete routing inventory](skill-routing.json) set instruction priority, not runtime configuration, tool enablement or automatic model selection. No dependency installation, global/plugin configuration, MCP connection or Blender launch is performed.

## Entry point and core responsibilities

Start StockVideoStudio work at `stock-video-studio`. The nine core Skills remain distinct owners of proposals/reviews; Python services retain job claims, gates, filesystem/state changes and audit. Auxiliary directors and generic Blender references do not become orchestrators. Selecting a Skill never approves content or starts execution.

| Core Skill | Responsibility |
| --- | --- |
| [stock-video-studio](../.agents/skills/stock-video-studio/SKILL.md) | Entry point and overall guarded coordination |
| [stock-video-director](../.agents/skills/stock-video-director/SKILL.md) | Concept, category and creative plan |
| [stock-video-reference-designer](../.agents/skills/stock-video-reference-designer/SKILL.md) | Reference prompts/intake/analysis |
| [blender-director](../.agents/skills/blender-director/SKILL.md) | Template and Scene technical coordination |
| [stock-video-renderer](../.agents/skills/stock-video-renderer/SKILL.md) | Preview/render process and resource gates |
| [stock-video-validator](../.agents/skills/stock-video-validator/SKILL.md) | Video/loop quality evidence and human review packets |
| [stock-video-converter](../.agents/skills/stock-video-converter/SKILL.md) | HD exclusively from validated encoded 4K |
| [stock-video-metadata](../.agents/skills/stock-video-metadata/SKILL.md) | Per-animation Title/Description/Keywords review |
| [stock-video-publisher](../.agents/skills/stock-video-publisher/SKILL.md) | Local video and copy-ready metadata for manual website entry; no CSV |

## Primary technical references

For each needed concern select **one primary reference** below. Secondary references are not loaded alongside it by default: use one for a named missing detail or explicit comparison and return one consolidated proposal to the core owner. Multiple concerns may require different primaries (for example camera plus materials); that does not create multiple job owners. Primaries were chosen to reduce overlap and separate responsibilities, not to certify upstream API compatibility or authorize scripts. Check actual Blender/version/tool capability before future use.

| Concern | Core owner | Primary technical reference | Secondary references |
| --- | --- | --- | --- |
| Scene organization and copied Template structure | `blender-director` | [blender-scene-setup](../.agents/skills/blender-scene-setup/SKILL.md) | [arjun988-scene-assembly](../.agents/skills/arjun988-scene-assembly/SKILL.md) |
| General modeling and blockout | `blender-director` | [arjun988-blender-modeler](../.agents/skills/arjun988-blender-modeler/SKILL.md) | — |
| Hard-surface geometry and modifiers | `blender-director` | [blender-hardsurface-modeling](../.agents/skills/blender-hardsurface-modeling/SKILL.md) | [arjun988-hard-surface](../.agents/skills/arjun988-hard-surface/SKILL.md), [arjun988-prop-artist](../.agents/skills/arjun988-prop-artist/SKILL.md), [arjun988-vehicle-artist](../.agents/skills/arjun988-vehicle-artist/SKILL.md) |
| Geometry Nodes and procedural systems | `blender-director` | [blender-geometry-nodes](../.agents/skills/blender-geometry-nodes/SKILL.md) | [arjun988-geometry-nodes](../.agents/skills/arjun988-geometry-nodes/SKILL.md), [arjun988-procedural-modeling](../.agents/skills/arjun988-procedural-modeling/SKILL.md) |
| Keyframes and analytic motion | `blender-director` | [blender-animation](../.agents/skills/blender-animation/SKILL.md) | [arjun988-animation](../.agents/skills/arjun988-animation/SKILL.md) |
| PBR and procedural materials | `blender-director` | [blender-pbr-materials](../.agents/skills/blender-pbr-materials/SKILL.md) | [arjun988-materials](../.agents/skills/arjun988-materials/SKILL.md) |
| Texture authoring and surface detail | `blender-director` | [blender-texturing](../.agents/skills/blender-texturing/SKILL.md) | [arjun988-texture-workflow](../.agents/skills/arjun988-texture-workflow/SKILL.md) |
| Lighting and look development | `blender-director` | [blender-lighting-lookdev](../.agents/skills/blender-lighting-lookdev/SKILL.md) | [arjun988-lighting](../.agents/skills/arjun988-lighting/SKILL.md), [arjun988-lookdev](../.agents/skills/arjun988-lookdev/SKILL.md) |
| Camera composition and movement | `blender-director` | [arjun988-camera-cinematography](../.agents/skills/arjun988-camera-cinematography/SKILL.md) | — |
| Eevee render settings and passes | `stock-video-renderer` | [blender-rendering](../.agents/skills/blender-rendering/SKILL.md) | [arjun988-rendering](../.agents/skills/arjun988-rendering/SKILL.md) |
| Compositor planning and visual effects | `blender-director` | [arjun988-compositing](../.agents/skills/arjun988-compositing/SKILL.md) | — |
| Mesh and scene asset diagnostics | `stock-video-validator` | [blender-asset-qa](../.agents/skills/blender-asset-qa/SKILL.md) | [arjun988-qa-review](../.agents/skills/arjun988-qa-review/SKILL.md) |
| NPR and toon implementation | `blender-director` | [blender-stylized-npr](../.agents/skills/blender-stylized-npr/SKILL.md) | — |
| Environment layout and modular components | `blender-director` | [blender-environment-kits](../.agents/skills/blender-environment-kits/SKILL.md) | [arjun988-environment-artist](../.agents/skills/arjun988-environment-artist/SKILL.md), [arjun988-vegetation-artist](../.agents/skills/arjun988-vegetation-artist/SKILL.md) |
| UV preparation and retopology | `blender-director` | [blender-retopology-uv](../.agents/skills/blender-retopology-uv/SKILL.md) | [arjun988-uv-workflow](../.agents/skills/arjun988-uv-workflow/SKILL.md), [arjun988-retopology](../.agents/skills/arjun988-retopology/SKILL.md) |
| Time-of-day lighting and atmosphere | `blender-director` | [blender-time-of-day](../.agents/skills/blender-time-of-day/SKILL.md) | — |
| Analytic weather proposals without simulation baking | `blender-director` | [blender-weather-fx](../.agents/skills/blender-weather-fx/SKILL.md) | [arjun988-vfx-fx](../.agents/skills/arjun988-vfx-fx/SKILL.md) |

`blender-lighting-lookdev` owns lighting reference work; camera composition/motion uses the camera primary, even though the lighting reference also contains camera tips. `blender-asset-qa` diagnoses scene/mesh assets; `stock-video-validator` owns final-video/loop review. `blender-rendering` supplies technical settings; `stock-video-renderer` owns the guarded Preview/render process. `stock-video-converter` owns video HD conversion; Blender VSE is not an HD-render substitute.

Compositing is a proposal/reference capability only: the selected MCP candidate's restricted policy may disable it. Do not silently bypass that policy or enable compositing without resolving adapter/Template acceptance. Weather reference selection does not permit simulation/bake. NPR technical implementation is distinct from the selected artistic style definition.

## Conditional and reserve libraries

| Role | Count | Selection rule |
| --- | --- | --- |
| Core | 9 | Preserve workflow responsibilities and gates |
| Primary technical | 17 | One per relevant concern |
| Secondary technical | 18 | Consult only for a specific gap/comparison with the mapped primary |
| Conditional style | 43 | Select only when the concept calls for that style, mood, world or visual era |
| Reference-only | 4 | Answer a specific API/pipeline question; never route/execute an independent pipeline |
| Reserve | 40 | Outside default Template-batch MVP routing; use only for a relevant explicitly scoped task |

Conditional style references (such as neon, realistic, minimalist or anime) guide visual intent through `stock-video-director`, then `blender-director` selects technical references. They do not create 43 execution paths or approved style packs. Record a versioned style definition when actually proposed/approved; upstream brands/game examples are not stock rights evidence.

Reference-only Skills are `blender-core` (API/context advice), `arjun988-blender-director` (alternative pipeline review), `blender-workflow-recipes` (examples) and `blender-pipeline-automation` (architecture examples). Their upstream "use first", CLI and queue-runner recipes never override this map. The latter is not the unattended runner; that runner must use guarded services and the reviewed MCP adapter.

Reserve includes game export/Unity/Unreal/Godot, collision/LOD/optimization, character/rigging/hair/clothing, simulation/baking, sculpting, Blender video editing, add-on development, archviz and game-genre references. This is an instruction-level default, not removal or an explicit-only invocation setting. Future authorized character/simulation/adapter work may consult the appropriate reserve Skill without changing the map merely to read it; executing/installing anything still needs the relevant scope/capabilities. Complete per-Skill assignments are in skill-routing.json.

## Routing examples and invariants

- Ten Cybersecurity Tunnel images: studio → concept/reference core owners → blender-director; consult scene setup, Geometry Nodes, materials, lighting and animation primaries only as needed. Add neon style only if selected. Stop at still review, then motion review, then the authorized render subset; never load every style or run a vendor batch script.
- A procedural question: start with blender-geometry-nodes. If a concrete modeling detail is missing, consult arjun988-procedural-modeling and document that gap; do not launch both as independent producers.
- Final frames: stock-video-renderer consults blender-rendering for Eevee settings. stock-video-validator retains whole-video/loop review, not a mesh QA substitute. Landscape HD comes only from accepted encoded landscape 4K through the converter; portrait FHD is a directly rendered target under the [latest profile plan](dual-aspect-presentations.md).
- Per-item metadata and delivery: metadata proposes verified `3D`/`3D animation` and suitable `vj loop` under the existing evidence rules; the user approves exact English text/order one animation at a time. Publisher provides the selected video and copy-ready metadata.md; the user uploads/enters website fields/submits personally. No CSV generation, SFTP, programmatic upload or browser automation.
- No MCP capability/connection: report the blocker. Never fall back to CLI/headless/UI or execute included Python. Loading references grants no installation, new-script authoring, session connection, render or automatic approval.

## Integrity and validation

All auxiliary Skill descriptions and local routing notes now identify their project roles; the arjun988 director's local metadata role is advisor. Core descriptions/responsibilities are preserved. Existing upstream bodies/scripts/licenses remain retained as reference material under the local boundaries. Installed vendor hashes/byte counts are updated to reflect the authorized routing adaptations; upstream commit/archive/file hashes and licenses are unchanged. No global/plugin Skill or existing UI invocation policy is changed.

Validation must check the complete 131-name inventory, nine core names, one primary per concern, secondary mappings, file links, frontmatter names/descriptions, unchanged source/license/script content and all vendor installed hashes. This is documentation/routing work, so no Blender/production tests are run. The bundled full Skill validator requires unavailable PyYAML (and its generic allowed-property set does not recognize some retained vendor compatibility fields); no dependency is installed to run it. Basic frontmatter/link/inventory checks are reported separately, not as full YAML validation or behavioral production certification.

Executed local checks: all 131 names/roles and 17 primary mappings passed; basic frontmatter and local links passed; all **507 vendor installed-file hashes/byte counts** matched. Both upstream file inventories/commit/archive hashes remained unchanged, and all 122 auxiliary bodies were verified preserved after the new routing prefix. No deleted/renamed files or changed vendor scripts/licenses. Git whitespace checks passed. Full PyYAML-based validation and Blender/production tests were not run.
