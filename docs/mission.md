# Mission, boundaries, and inspection

Status: proposed Phase 0 specification, 2026-11-28. [Requirements](requirements.md) define normative behavior; [roadmap](roadmap.md) lists approval decisions.

## Mission

Enable an operator to request original stock video animations in natural language and receive reproducible, reviewable Blender productions and technically validated deliverables. Optimize maintainability, portability, quality, traceability, and recovery before throughput. Commercial suitability is a production goal; originality checks and reference provenance do not guarantee legal clearance or marketplace acceptance.

Success is one complete Cybersecurity Tunnel Loop produced within a single workspace, with verified reference, non-destructive scene work, human review, validated 4K and HD outputs, accurate English metadata, and durable production history. A second run must resume safely or create a new unique project, never silently replace the first.

## Scope

Design category and keyword catalogs; concept and reference workflows; master templates; Blender scene creation; previews and seamless loops; quality validation; render queues; downconversion; metadata; history and similarity checks; batch/resumable operation; platform-specific preparation; controlled uploading; and human submission. Initial delivery is a local operator workflow. No web dashboard, hosted service, distributed workers, unattended submission, or marketplace earnings system is planned.

Phase 0 originally created the 11 requested Markdown documents. The 2026-11-29 documentation-only interview revision adds the linked decision, Phase 1 and metadata contracts. All runtime schemas, command names, code modules, skills, catalogs, policies, and profiles described here are proposals for later phases.

## Environment evidence

Inspection used read-only directory listings, executable lookup, version queries, skill-file reads, and a bounded source-asset scan. No credentials or environment variable values were read.

| Observation | Evidence / limit |
| --- | --- |
| Active workspace | `/Users/chainarongjaykeaw/Projects/StockVideoStudio`, empty at initial inspection |
| Host | Darwin arm64; no GPU/RAM/storage benchmark performed |
| Python | `/usr/bin/python3`, version 3.9.6; not the proposed implementation baseline |
| Git | `/usr/bin/git`, version 2.54.0 (Apple Git-157); no repository was initialized |
| Executables not found on PATH | Blender, FFmpeg, FFprobe, git-lfs; this does not prove no installation exists elsewhere |
| Applications | No Blender application observed in `/Applications`; alternate locations were not searched |
| Source assets | No `.blend`, `.blend1`, `.fbx`, `.glb`, `.mp4`, or project `SKILL.md` found within depth 4 of `/Users/chainarongjaykeaw/Projects` |
| Existing instructions | No AGENTS.md found in the workspace, searched nearby tree, or checked ancestor locations |
| Original Windows root | `D:\Projects\StockVideoStudio` was supplied in the brief but is not mounted/accessible here |
| Providers | Built-in image-generation tool is exposed to this session; no generation was attempted. API credentials, ComfyUI availability, commercial terms, and future-session availability were not checked |

This scan is not an inventory of the whole machine or Windows computer. No external assets were modified, moved, renamed, or migrated. File contents of unrelated neighboring projects were not inspected.

## Reusable components

| Component inspected | Reuse proposal | Boundary |
| --- | --- | --- |
| Installed `imagegen` SKILL.md | Reuse provider invocation, structured prompts, reference inspection, and preservation guidance through the reference-designer skill | Do not duplicate the provider implementation or edit the installed skill; reconcile its external default output location with workspace policy |
| Installed `skill-creator` SKILL.md | Reuse concise skill frontmatter, distinct routing, progressive references, and validation procedure when actual skills are authored | No skills are created or modified in Phase 0 |
| Installed Vercel `build-agents` SKILL.md | Reuse separation of instructions/tools and durable-job concerns | Its framework default is inapplicable to the explicitly requested Python/Codex stack; no eve/Vercel dependency is introduced |
| Existing Python/Git | Environment inspection and future development starting point | Supported Python baseline and Git LFS still require setup decisions |
| Blender templates / reusable media | None identified in the inspected scope | Request source locations in a later optional inventory; do not invent a usable tunnel template |

Inspected files are under the installed Codex skill/plugin roots, outside the project. Do not depend on those machine-specific absolute paths at runtime. Future project skills must state optional tool capabilities and missing-capability behavior.

## Assumptions

A single operator and one local render worker are sufficient for MVP. Filesystem is a local disk with adequate free space. The operator can obtain asset rights evidence and supply a reference if generation is unavailable. Proposed deliverable is silent SDR, with no recognizable people, brands, protected characters, embedded text, or external footage. The operator chooses the target platform before asserting submission readiness.

The provider-independent design must support manual and interactive generation without pretending that Codex session tools are callable from Python. Built-in tools can stage outputs outside the workspace; strict containment requires an approved exception for copying such outputs in, or manual import instead. This is an unresolved decision, not a silent exception.

## Accepted scope revision

See [interview decisions](interview-decisions.md). Support template and new-scene routes, independent style/technique/motion catalogs, loops and start–end clips. Eevee/one-shot/16:9/no bake first. Tunnel reaches full generic MVP; Object Reveal and new procedural probes stop at Preview. User confirms plans, references, scripts when new, scoped previews, render estimates and metadata. Target platform is undecided; generic preparation is distinct from platform-ready submission. Existing user Tunnel file inspection is deferred before Phase 3 and does not block Phase 1.
