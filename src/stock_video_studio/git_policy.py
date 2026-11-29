"""Read-only working-tree tracking audit; never stages or configures Git/LFS."""
from pathlib import Path
import subprocess

from .backup import excluded
from .configuration import require
from .workspace import _parts

LARGE_BYTES=10*1024*1024  # review threshold, not GitHub's upload limit
BINARY_SUFFIXES={'.blend','.fbx','.glb','.gltf','.obj','.abc','.vdb','.usd','.usdc','.usdz',
                 '.mp4','.mov','.mkv','.avi','.webm','.m4v','.mpeg','.mpg','.exr'}
EXCLUDED_PROBES=('projects/probe.txt','runtime/probe.txt','platforms/adobe/records/probe.json',
                 '.env','config/local.json','.venv/probe.txt','src/__pycache__/probe.pyc',
                 'assets/intake/probe.txt','templates/blender/master.blend','renders/probe.MP4',
                 'state.sqlite3-journal','.workspace-write.lock')
TRACKABLE_PROBES=('.agents/skills/stock-video-studio/SKILL.md','AGENTS.md','README.md',
                  'docs/probe.md','src/probe.py','config/defaults.json','catalog/probe.json',
                  'catalog/keywords/probe.json','prompts/probe.txt','scripts/probe.py','tests/probe.py')


def _run(ws,args,data=None):
    try:
        result=subprocess.run(['git','-C',str(ws.root),*args],input=data,capture_output=True,timeout=30)
    except subprocess.TimeoutExpired:
        raise OSError('Git audit timed out.') from None
    return result


def audit(ws):
    root=_run(ws,['rev-parse','--show-toplevel'])
    require(root.returncode==0 and Path(root.stdout.decode().strip()).resolve()==ws.root,
            'Audit requires this workspace to be a Git repository root.')
    tracked=_run(ws,['ls-files','-z'])
    require(tracked.returncode==0,'Cannot enumerate tracked files.')
    findings=[];names=tracked.stdout.decode('utf-8').split('\0')[:-1]
    for name in names:
        parts=_parts(name);suffix=Path(name).suffix.casefold()
        reason=excluded(name)
        if parts[0] in ('projects','runtime') or (parts[0]=='platforms' and 'records' in parts[1:]):
            reason='production/runtime/submission record tracked'
        if name.startswith('assets/intake/') or suffix in BINARY_SUFFIXES or '.blend' in Path(name).name.casefold():
            reason='production or unapproved binary tracked'
        path=ws.path(name)
        if path.exists():
            if path.stat().st_size>LARGE_BYTES:reason='large file requires explicit LFS/storage review'
            if path.is_file():
                with path.open('rb') as incoming:
                    if b'\0' in incoming.read(8192):reason=reason or 'binary requires explicit tracking review'
        else:reason=reason or 'tracked file missing from working tree'
        if reason:findings.append({'path':name,'reason':reason})
    probes=(*EXCLUDED_PROBES,*TRACKABLE_PROBES)
    checked=_run(ws,['check-ignore','--no-index','-z','--stdin'],
                 b'\0'.join(p.encode() for p in probes)+b'\0')
    require(checked.returncode in (0,1),'Cannot inspect Git ignore rules.')
    ignored=set(checked.stdout.decode().split('\0'))-{''}
    missing=sorted(set(EXCLUDED_PROBES)-ignored)
    blocked=sorted(set(TRACKABLE_PROBES)&ignored)
    return {'passed':not(findings or missing or blocked),'tracked_files':len(names),'findings':findings,
            'missing_exclusions':missing,'blocked_tracking':blocked,
            'probe_count':len(probes),'large_review_bytes':LARGE_BYTES,
            'limitations':'Current index/worktree and representative ignore probes only; no history or content secret scan.'}
