# Auxiliary Blender Skills for StockVideoStudio

Installed on 2026-11-29 (Asia/Bangkok) at the user's request from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills), pinned to commit `ab601e27a247c18773924188eb580f81c561b249`.

## Scope

28 auxiliary Skills are copied into this repository's `.agents/skills/`, alongside the existing nine StockVideoStudio core Skills: **37 project Skills after this installation**. The nine core Skills and their responsibilities remain unchanged. `stock-video-studio` remains the entry point; `blender-director` coordinates Blender proposals through the existing guarded services. The auxiliary package supplies technical references and scripts, not another orchestration/state/approval authority or proof that every listed technique is enabled.

Installation used the existing Codex skill-installer helper with an explicit project destination and pinned commit. No upstream install script, package installer, Blender/add-on/MCP installer, global/plugin configuration or vendor Python script was executed. The upstream installer was not used: it offers global/symlink installation and destination removal, conflicting with this project's copy/no-overwrite requirements. Existing Skill directories were checked for collisions before installing; none were replaced.

## Local policy adaptation

Each added SKILL.md retains its upstream frontmatter/content and has a StockVideoStudio integration boundary inserted immediately after frontmatter. This makes the following local requirements visible even when the auxiliary Skill is loaded directly:

- MCP is mandatory; upstream headless/direct CLI fallback and automatic first-session script/probe instructions are inactive. The guarded MCP adapter remains unimplemented/unverified. Missing capabilities block actual work.
- Existing services own claims, state, artifact hashes, approvals, paths and audit history. A technical Skill cannot independently approve/claim/render.
- Read/review scripts before proposing execution. Loading/installing a Skill does not authorize arbitrary code, new job scripts, cleanup, overwrites, asset downloads, installation or connection.
- Use authorized copies and new absent output names; preserve originals/masters/failed attempts.
- Existing Eevee/one-worker/16:9/no-bake MVP scope and Reference/plan/Preview/budget/metadata gates remain. Cycles, simulation/baking and add-ons remain separately scoped future capabilities.
- Manual Upload only; no SFTP/programmatic upload or automatic submission.

The upstream package advertises Blender 5.2 LTS+ and verification on 5.3. This is upstream documentation, not a compatibility claim for this machine, this project's adapter, a particular MCP server or the actual Tunnel assets. Do not infer supported engine/API identifiers without actual version/capability acceptance.

## Integrity, license and portability

[Installation manifest](vendor/blender-skills/installation.json) records the pinned commit, source archive SHA-256, all upstream Skill-file hashes, installed-file hashes and local adaptations. An exact [upstream MIT license](vendor/blender-skills/LICENSE) is retained centrally and in each installed Skill. No vendor AGENTS.md replaces this project's instructions.

The inspected source archive/inspection record is retained under ignored `runtime/skill-installs/` for local audit; no archive/media binaries are added to Git. The installed copies and tracked provenance/license are sufficient for another checkout without symlinks back to this Mac. No dependency or tool version is automatically downloaded on another PC. New project Skills become available on the next turn; installation is not live Blender/MCP activation. No Git commit/push is performed by the install request.

## Installed auxiliary Skills
- [`blender-addon-development`](../.agents/skills/blender-addon-development/SKILL.md)
- [`blender-animation`](../.agents/skills/blender-animation/SKILL.md)
- [`blender-asset-qa`](../.agents/skills/blender-asset-qa/SKILL.md)
- [`blender-character-rigging`](../.agents/skills/blender-character-rigging/SKILL.md)
- [`blender-clothing`](../.agents/skills/blender-clothing/SKILL.md)
- [`blender-core`](../.agents/skills/blender-core/SKILL.md)
- [`blender-environment-kits`](../.agents/skills/blender-environment-kits/SKILL.md)
- [`blender-export-pipelines`](../.agents/skills/blender-export-pipelines/SKILL.md)
- [`blender-facial-shapekeys`](../.agents/skills/blender-facial-shapekeys/SKILL.md)
- [`blender-game-optimization`](../.agents/skills/blender-game-optimization/SKILL.md)
- [`blender-geometry-nodes`](../.agents/skills/blender-geometry-nodes/SKILL.md)
- [`blender-hair-grooming`](../.agents/skills/blender-hair-grooming/SKILL.md)
- [`blender-hardsurface-modeling`](../.agents/skills/blender-hardsurface-modeling/SKILL.md)
- [`blender-lighting-lookdev`](../.agents/skills/blender-lighting-lookdev/SKILL.md)
- [`blender-pbr-materials`](../.agents/skills/blender-pbr-materials/SKILL.md)
- [`blender-pipeline-automation`](../.agents/skills/blender-pipeline-automation/SKILL.md)
- [`blender-rendering`](../.agents/skills/blender-rendering/SKILL.md)
- [`blender-retopology-uv`](../.agents/skills/blender-retopology-uv/SKILL.md)
- [`blender-scene-setup`](../.agents/skills/blender-scene-setup/SKILL.md)
- [`blender-sculpting`](../.agents/skills/blender-sculpting/SKILL.md)
- [`blender-simulation`](../.agents/skills/blender-simulation/SKILL.md)
- [`blender-stylized-npr`](../.agents/skills/blender-stylized-npr/SKILL.md)
- [`blender-texture-baking`](../.agents/skills/blender-texture-baking/SKILL.md)
- [`blender-texturing`](../.agents/skills/blender-texturing/SKILL.md)
- [`blender-time-of-day`](../.agents/skills/blender-time-of-day/SKILL.md)
- [`blender-video-editing`](../.agents/skills/blender-video-editing/SKILL.md)
- [`blender-weather-fx`](../.agents/skills/blender-weather-fx/SKILL.md)
- [`blender-workflow-recipes`](../.agents/skills/blender-workflow-recipes/SKILL.md)

## Installation verification

Verified all 143 installed vendor files against the recorded installed hashes, parsed 71 Python files without executing them, checked all 28 new Skill frontmatter names/policy boundaries and local Markdown links, and counted 37 project Skills. Git whitespace and exclusion audit passed; the source archive/cache stays ignored. These are static installation checks, not upstream or local Blender render tests. No Blender/MCP connection, production job, dependency installation or Git commit/push was performed.

A later user request added [94 namespaced arjun988 Skills](arjun988-blender-skills-integration.md); the current project total is 131. This does not replace any EL4CTEO copy or change the nine core responsibilities.

## Local routing update

Read [Skill routing priorities](skill-routing.md). The original 28 auxiliaries remain, with local role-specific descriptions and routing notes. Primary technical references are selected per concern; blender-core/workflow-recipes/pipeline-automation are reference-only and cannot override the project entry point or execute CLI queues. Updated installed hashes reflect these adaptations; source/archive hashes and scripts/licenses remain unchanged. Manual website upload uses copy-ready metadata, no CSV.
