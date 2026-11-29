# Portable environment setup

Targets: Windows, macOS and Linux with standard CPython **3.12.15** and sqlite3/venv support. This is a foundation environment helper, not a production animation application. No promise that every device/OS/GPU can run Blender. Current runtime evidence: macOS arm64 only; Windows/Linux are implementation targets awaiting actual tests.

## What travels with the project

Clone repository into any suitable local directory. Relative paths derive from the setup script location, not the current shell directory or the old Mac/Windows path. `.python-version` is the shared version request. Python binaries, .venv, credentials and machine executable paths are local to each machine. Production projects, runtime database and ignored Blender assets require separately authorized backup/restore; see [PC handoff](setup-pc.md).

## Check without changes

Use an existing exact 3.12.15 interpreter:

```text
python -B scripts/setup_environment.py
```

Here `python` means the selected interpreter, not necessarily the system default. With uv already installed and the selected interpreter available, the same command works in PowerShell or POSIX shells without downloads:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/setup_environment.py
```

No pip packages, application dependencies or network services are needed. If Python/uv is missing, stop and arrange installation separately under user authorization; the helper cannot run on a machine without Python. Missing exact Python returns failure rather than choosing a different version or fetching it. No automated installer or remote script execution is included.

The report prints OS/architecture, Python path/version, SQLite backup availability, free disk bytes and discovered tool paths. Blender/FFmpeg detection only searches PATH: missing paths do not prove no application is installed. It does not execute Blender, test GPUs, render, open .blend, generate a database or claim production readiness. Missing production tools do not block the foundation report; missing pinned Python/SQLite backup support does.

## Create a local environment explicitly

When setup is authorized and .venv does not exist:

```text
uv run --no-project --no-python-downloads --offline --python 3.12.15 python -B scripts/setup_environment.py --create-venv
```

Or run the script with the exact interpreter directly if uv is unavailable. The helper uses standard-library venv with no pip installation, no packages and no automatic downloads. It exclusively allocates .venv and refuses occupied paths including links. If setup fails, partial output is preserved for inspection; never automatically clear/rebuild an existing environment. Rerunning the read-only command remains safe. This helper does not reuse or certify a pre-existing .venv; inspect it explicitly rather than overwrite it.

Invoke the generated interpreter directly; shell activation and execution-policy changes are unnecessary:

| OS | Interpreter |
| --- | --- |
| Windows | `.\.venv\Scripts\python.exe` |
| macOS / Linux | `./.venv/bin/python` |

Append `--version` to inspect it. Do not copy .venv across machines or operating systems. Tests use `-B -m unittest discover -s tests -v`; these cover the setup helper and Phase 1.2 workspace service, not a complete production application.

## Blender and development scope

Choose an OS/CPU-specific Blender build only after confirming GPU/driver/RAM and source compatibility. Mac recommendation is documented in [environment report](phase-1-1-environment.md); it is not a Windows/Linux binary choice or certification. Match validated Blender/toolchain versions when moving jobs; recheck frame/cache reuse compatibility. Templates/production cannot be restored via Git alone while binaries remain ignored pending LFS strategy.

This user-authorized portable setup task adds only the environment helper and its tests. The separately authorized Phase 1.2 workspace/path service is now implemented; see [workspace report](phase-1-2-workspace.md). Application CLI, dependency installation, rendering and Phase 1.7 remain unstarted; workflow gates/jobs are implemented (see [Phase 1.6](phase-1-6-workflow.md)); Phase 1.5 foundation SQLite/artifact storage now exists (see [repository report](phase-1-5-repository.md)); pure project hierarchy/impact models also exist (see [Phase 1.4](phase-1-4-projects.md)); configuration/catalog/keyword-review services now exist (see [Phase 1.3](phase-1-3-catalogs.md)). The helper's exclusive .venv allocation is setup protection, not completion of the Phase 1.2 acceptance gate. No commit/push occurs unless requested.

## Verification record

On macOS arm64 with CPython 3.12.15: six unittest cases passed: read-only behavior, wrong-version rejection, occupied directory preservation, occupied file preservation, failed-attempt preservation and actual local venv creation/version check. Isolated fixtures/venvs were created under ignored runtime/setup-tests/ and retained. No pip or third-party packages were installed. Project-root .venv was not created during verification.

Official background: [uv Python management](https://docs.astral.sh/uv/guides/install-python/), [uv environments](https://docs.astral.sh/uv/pip/environments/), [Python venv](https://docs.python.org/3.12/library/venv.html). Installed uv help was checked for offline/no-download options. Revalidate on destination machines before claiming OS support.

## Foundation CLI added in Phase 1.7

Use `python -B scripts/studio.py --help` with the pinned interpreter, or the existing offline uv invocation above substituting scripts/studio.py doctor. No package install is needed. Read-only doctor/config/catalog/status commands and explicit init/migration/job-cancel/resume/manifest operations are documented in [CLI contract](phase-1-7-cli.md). Read-only queries use SQLite mode=ro and never create a missing DB. The full production application is still unavailable; Phase 1.8 is unstarted.
