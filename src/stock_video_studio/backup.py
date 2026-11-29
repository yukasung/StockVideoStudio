"""Self-contained, verified local snapshots and isolated no-clobber restore.

Trusted local filesystem and explicitly quiesced external writers are required.
No archive extraction, deletion, package install, remote transfer or job resume.
"""
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
from uuid import uuid4

from .configuration import decode_json, digest, encode_json, fields, require, text
from .catalogs import _hash
from .repository import Repository
from .workspace import Workspace, _parts, _key

ROOTS = {'.agents','docs','config','catalog','styles','templates','assets','prompts',
         'projects','src','platforms','scripts','tests'}
RUNTIME_ROOTS = {'intake','logs','jobs'}
SKIP_DIRS = {'.git','.venv','venv','env','__pycache__','.pytest_cache','.mypy_cache',
             '.ruff_cache','.tox','.nox','.secrets','secrets','credentials'}
SECRET_NAMES = {'credentials.json','token.json','tokens.json','id_rsa','id_ed25519'}
SECRET_SUFFIXES = {'.pem','.key','.p12','.pfx'}
CONTROL_BUNDLE = '_control/git-history.bundle'


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def safe_name(value):
    require(isinstance(value,str) and re.fullmatch('[a-z0-9][a-z0-9-]{0,63}',value),
            'Use a short lowercase snapshot/recovery identity.')
    return value


def excluded(relative):
    if relative in ('.git','.workspace-write.lock'):return 'repository/control file'
    parts=_parts(relative)
    lower=[part.casefold() for part in parts];name=lower[-1]
    if any(part in SKIP_DIRS for part in lower):return 'environment/cache/secret directory'
    if name in ('.ds_store','thumbs.db','desktop.ini','.workspace-write.lock') or name.startswith('._'):
        return 'OS/control file'
    if (name.startswith('.env') or name in SECRET_NAMES or Path(name).suffix in SECRET_SUFFIXES
            or name.startswith(('client_secret','service-account','service_account'))
            or (name.startswith('credentials.') and name.endswith('.json'))):return 'credential/local secret file'
    if parts[0]=='config' and (name.startswith('local.') or '.local.' in name):return 'machine-local settings'
    if name.endswith(('.pyc','.pyo')):return 'Python cache'
    if name.endswith(('.sqlite','.sqlite3','.db','-wal','-shm','-journal')):return 'database/sidecar copied only through snapshot API'
    return None


def _fingerprint(workspace,relative):
    path=workspace.path(relative)
    require(stat.S_ISREG(path.lstat().st_mode),'Snapshot members must be regular files.')
    h=hashlib.sha256();size=0
    flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0)
    with os.fdopen(os.open(path,flags),'rb') as file:
        require(stat.S_ISREG(os.fstat(file.fileno()).st_mode),'Snapshot member is not regular.')
        for chunk in iter(lambda:file.read(1024*1024),b''):
            h.update(chunk);size+=len(chunk)
    return h.hexdigest(),size


def _copy(source_ws,source_relative,target_ws,target_relative):
    source=source_ws.path(source_relative)
    require(stat.S_ISREG(source.lstat().st_mode),'Only regular files can be copied.')
    target_ws._parents(target_relative)
    target=target_ws._destination(target_relative)
    flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0)
    h=hashlib.sha256();size=0;first=True
    with os.fdopen(os.open(source,flags),'rb') as incoming:
        require(stat.S_ISREG(os.fstat(incoming.fileno()).st_mode),'Only regular files can be copied.')
        fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_BINARY',0),0o600)
        with os.fdopen(fd,'wb') as outgoing:
            for chunk in iter(lambda:incoming.read(1024*1024),b''):
                if first:
                    require(not chunk.startswith(b'version https://git-lfs.github.com/spec/v1\n'),
                            'Unresolved Git LFS pointer; obtain actual object before backup.')
                    first=False
                outgoing.write(chunk);h.update(chunk);size+=len(chunk)
            outgoing.flush();os.fsync(outgoing.fileno())
    return h.hexdigest(),size


def _git(workspace,*args):
    try:
        result=subprocess.run(['git','-C',str(workspace.root),*args],capture_output=True,text=True,timeout=60)
    except subprocess.TimeoutExpired:
        raise OSError('Local Git snapshot timed out; partial attempt retained.') from None
    require(result.returncode==0,'Local Git snapshot operation failed.')
    return result.stdout.strip()


class BackupService:
    def __init__(self,workspace):
        self.workspace=workspace

    def _prefix(self,relative):
        parts=_parts(relative)
        require(len(parts)==3 and parts[:2]==['runtime','backups'],'Expected runtime/backups/<id>.')
        safe_name(parts[2]);self.workspace.path(relative)
        return relative

    def _referenced_files(self,repo):
        paths=set()
        if repo is None:return paths
        for row in repo.db.execute('SELECT path FROM artifact_intents'):
            if os.path.lexists(repo.workspace.path(row[0])):paths.add(row[0])
        for row in repo.db.execute('SELECT bindings FROM approvals'):
            paths.update(v['path'] for v in decode_json(row[0]).values())
        if repo.db.execute('PRAGMA user_version').fetchone()[0]>=2:
            for row in repo.db.execute('SELECT specification FROM workflow_jobs'):
                paths.update(v['path'] for v in decode_json(row[0])['inputs'].values())
        if repo.db.execute('PRAGMA user_version').fetchone()[0]==3:
            paths.update(row[0] for row in repo.db.execute('SELECT path FROM intake_files'))
        return paths

    def _inventory(self,referenced):
        selected=set();omitted={}
        def walk(relative):
            reason=excluded(relative)
            if reason:
                omitted[relative]=reason;return
            path=self.workspace.path(relative)  # rejects links/junctions before descending
            if path.is_dir():
                for child in sorted(path.iterdir(),key=lambda p:p.name):
                    walk(relative+'/'+child.name)
            else:
                require(stat.S_ISREG(path.lstat().st_mode),'Special files are not backed up.')
                # Plain config JSON must not contain literal credential fields.
                if relative.startswith('config/') and path.suffix=='.json':
                    value=decode_json(self.workspace.read_bytes(relative))
                    def credentials(item):
                        if isinstance(item,dict):
                            return any((k.casefold() in {'password','api_key','secret','access_token','token'} and bool(v))
                                       or credentials(v) for k,v in item.items())
                        return isinstance(item,list) and any(credentials(v) for v in item)
                    if credentials(value):omitted[relative]='credential-bearing config';return
                selected.add(relative)
        for path in sorted(self.workspace.root.iterdir(),key=lambda p:p.name):
            if path.name=='runtime' or path.name=='.git':continue
            if path.name in ROOTS or not path.is_dir():walk(path.name)
        runtime=self.workspace.path('runtime')
        if runtime.exists():
            for name in sorted(RUNTIME_ROOTS):
                path=self.workspace.path('runtime/'+name)
                if path.exists():walk('runtime/'+name)
        for relative in sorted(referenced):
            require(not excluded(relative),'A required DB input would be excluded by secret/environment policy.')
            walk(relative)
            require(relative in selected,'A required DB input is excluded or missing.')
        return sorted(selected),omitted

    def create(self,*,quiesced,source_only=False,database='runtime/studio.sqlite3',backup_id=None):
        require(quiesced is True,'Stop workers and all external file writers before backup.')
        require(type(source_only) is bool,'Invalid source-only flag.')
        backup_id=safe_name(backup_id or uuid4().hex)
        prefix='runtime/backups/'+backup_id
        repo=None
        if not source_only:
            parts=_parts(database)
            require(len(parts)>1 and parts[1] not in ('backups','restores','migrations')
                    and not parts[1].endswith('-tests'),'Reserved database location.')
            repo=Repository(self.workspace,database,read_only=False)
        try:
            with self.workspace._writer():
                if repo is not None:
                    require(not repo.db.in_transaction,'Cannot back up an active caller transaction.')
                with repo.transaction() if repo else nullcontext():
                    if repo and repo.db.execute('PRAGMA user_version').fetchone()[0]>=2:
                        require(not repo.db.execute("SELECT 1 FROM workflow_jobs WHERE status='running'").fetchone(),
                                'Running/cancel-pending workers must stop before backup.')
                    references=self._referenced_files(repo)
                    inventory,omitted=self._inventory(references)
                    require({'README.md','AGENTS.md','.python-version','catalog/catalog-v001.json'}<=set(inventory),
                            'Required workspace markers/catalog are missing.')
                    initial={path:_fingerprint(self.workspace,path) for path in inventory}
                    destination=self.workspace.path(prefix)
                    require(not os.path.lexists(destination),'Backup destination already exists.')
                    self.workspace._parents(prefix)
                    destination.mkdir()  # exclusive reservation; never merge even an empty directory
                    self.workspace._create(prefix+'/ATTEMPT.json',encode_json({'id':backup_id,'created_at':timestamp()}))
                    entries=[]
                    for relative in inventory:
                        sha,size=_copy(self.workspace,relative,self.workspace,prefix+'/payload/'+relative)
                        require((sha,size)==initial[relative],'Source changed during capture.')
                        entries.append({'path':relative,'sha256':sha,'bytes':size})
                    db_info=None
                    if repo:
                        output=prefix+'/payload/'+database
                        self.workspace._create(output,b'')
                        # A separate reader can back up while the main connection holds
                        # BEGIN IMMEDIATE, preventing DB writes without backing up its own write transaction.
                        reader=sqlite3.connect(self.workspace.path(database).as_uri()+'?mode=ro',uri=True)
                        target=sqlite3.connect(self.workspace.path(output))
                        try:
                            reader.backup(target)
                            target.execute('PRAGMA journal_mode=DELETE')
                            require(target.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Snapshot integrity failed.')
                            require(not target.execute('PRAGMA foreign_key_check').fetchall(),'Snapshot FK check failed.')
                        finally:target.close();reader.close()
                        sha,size=_fingerprint(self.workspace,output)
                        entries.append({'path':database,'sha256':sha,'bytes':size})
                        db_info={'path':database,'schema_version':repo.db.execute('PRAGMA user_version').fetchone()[0],
                                 'event_sequence':repo.db.execute('SELECT COALESCE(MAX(id),0) FROM events').fetchone()[0]}
                    git_info={'state':'no_repository'}
                    if os.path.lexists(self.workspace.root/'.git'):
                        require(shutil.which('git') is not None,'Git required to preserve repository history.')
                        require(Path(_git(self.workspace,'rev-parse','--show-toplevel')).resolve()==self.workspace.root,
                                'Unexpected Git repository root.')
                        head=subprocess.run(['git','-C',str(self.workspace.root),'rev-parse','--verify','HEAD'],
                                            capture_output=True,text=True,timeout=20)
                        if head.returncode==0:
                            git_info={'state':'bundled','head':head.stdout.strip(),
                                      'dirty':bool(_git(self.workspace,'status','--porcelain'))}
                            bundle=prefix+'/payload/'+CONTROL_BUNDLE
                            self.workspace._parents(bundle)
                            _git(self.workspace,'bundle','create',str(self.workspace.path(bundle)),'--all')
                            require(_git(self.workspace,'rev-parse','HEAD')==git_info['head'],
                                    'Git HEAD changed during snapshot.')
                            sha,size=_fingerprint(self.workspace,bundle)
                            entries.append({'path':CONTROL_BUNDLE,'sha256':sha,'bytes':size})
                        else:git_info={'state':'unborn'}
                    # Detect changes to file bytes AND selected membership during capture.
                    second,_=self._inventory(references)
                    require(second==inventory,'Workspace file set changed during backup.')
                    by_path={entry['path']:entry for entry in entries}
                    for relative in inventory:
                        require(_fingerprint(self.workspace,relative)==(by_path[relative]['sha256'],by_path[relative]['bytes']),
                                'Source changed during backup; partial backup preserved.')
                    if repo:self._verify_database_payload(prefix,db_info,by_path)
                    manifest={'schema_version':1,'id':backup_id,'created_at':timestamp(),
                              'source_only':source_only,'database':db_info,'git':git_info,
                              'files':sorted(entries,key=lambda e:e['path']),'omitted':omitted,
                              'recovery':'No automatic job resume; recheck host/process/toolchain before use.'}
                    raw=encode_json(manifest)
                    self.workspace._create(prefix+'/manifest.json',raw)
                    self._verify(prefix,require_complete=False)
                    self.workspace._create(prefix+'/COMPLETE.json',encode_json({'manifest_sha256':digest(raw)}))
            return prefix
        finally:
            if repo:repo.close()

    def _verify_database_payload(self,prefix,db_info,files):
        if db_info is None:return
        payload=Workspace(self.workspace.path(prefix+'/payload'))
        with Repository(payload,db_info['path'],read_only=True) as saved:
            saved.integrity_check()
            require(saved.db.execute('PRAGMA user_version').fetchone()[0]==db_info['schema_version'],'DB schema mismatch.')
            require(saved.db.execute('SELECT COALESCE(MAX(id),0) FROM events').fetchone()[0]==db_info['event_sequence'],
                    'DB event sequence mismatch.')
            require(not (saved.db.execute("SELECT 1 FROM workflow_jobs WHERE status='running'").fetchone()
                         if db_info['schema_version']>=2 else False),'Backup contains a live worker claim.')
            for row in saved.db.execute('SELECT path,sha256,bytes FROM artifacts'):
                item=files.get(row['path'])
                require(item is not None and (item['sha256'],item['bytes'])==(row['sha256'],row['bytes']),
                        'Registered artifact missing/changed in snapshot.')
            for relative in self._referenced_files(saved):
                require(relative in files,'Referenced evidence/input omitted from snapshot.')
            for row in saved.db.execute('SELECT bindings FROM approvals'):
                for binding in decode_json(row[0]).values():
                    require(files[binding['path']]['sha256']==binding['sha256'],'Creation evidence hash mismatch.')

            if db_info['schema_version']>=2:
                for row in saved.db.execute('SELECT specification FROM workflow_jobs'):
                    for binding in decode_json(row[0])['inputs'].values():
                        require(files[binding['path']]['sha256']==binding['sha256'],
                                'Workflow input hash mismatch.')

            if db_info['schema_version']==3:
                for row in saved.db.execute('SELECT path,sha256,bytes FROM intake_files'):
                    require(row['path'] in files and (files[row['path']]['sha256'],files[row['path']]['bytes'])
                            ==(row['sha256'],row['bytes']),'Intake snapshot evidence missing/changed.')

    def _verify(self,relative,*,require_complete=True):
        prefix=self._prefix(relative)
        raw=self.workspace.read_bytes(prefix+'/manifest.json')
        manifest=decode_json(raw)
        fields(manifest,('schema_version','id','created_at','source_only','database','git','files','omitted','recovery'))
        require(type(manifest['schema_version']) is int and manifest['schema_version']==1,'Unsupported backup schema.')
        require(manifest['id']==prefix.split('/')[-1],'Backup identity mismatch.')
        require(type(manifest['source_only']) is bool and isinstance(manifest['files'],list),'Malformed backup manifest.')
        if require_complete:
            receipt=decode_json(self.workspace.read_bytes(prefix+'/COMPLETE.json'))
            fields(receipt,('manifest_sha256',))
            require(receipt['manifest_sha256']==digest(raw),'Backup is incomplete or manifest changed.')
        if manifest['database'] is not None:
            fields(manifest['database'],('path','schema_version','event_sequence'))
            Repository.database_path(Workspace(self.workspace.path(prefix+'/payload')),manifest['database']['path'])
        files={};portable=set()
        for entry in manifest['files']:
            fields(entry,('path','sha256','bytes'))
            path=entry['path'];parts=_parts(path);_hash(entry['sha256'])
            require(type(entry['bytes']) is int and entry['bytes']>=0,'Invalid backup member size.')
            require(path not in files and _key(path) not in portable,'Duplicate snapshot member.')
            require(path!= 'runtime/restore-review.json' and not path.startswith('runtime/restore-information/'),'Reserved restore review path.')
            if path!=CONTROL_BUNDLE:
                is_db=manifest['database'] is not None and path==manifest['database'].get('path')
                require(not excluded(path) or is_db,'Forbidden backup member.')
                require(parts[0] not in ('_control','.git'),'Invalid control payload.')
                require(len(parts)==1 or parts[0] in ROOTS or parts[0]=='runtime','Unknown payload root.')
                if parts[0]=='runtime':
                    require(len(parts)>1 and parts[1] not in ('backups','restores','migrations')
                            and not parts[1].endswith('-tests'),'Recursive/test runtime payload is forbidden.')
            require(_fingerprint(self.workspace,prefix+'/payload/'+path)==(entry['sha256'],entry['bytes']),
                    'Backup member missing or hash mismatch.')
            files[path]=entry;portable.add(_key(path))
        require({'README.md','AGENTS.md','.python-version','catalog/catalog-v001.json'}<=files.keys(),
                'Workspace bootstrap files missing.')
        if manifest['database'] is not None:
            fields(manifest['database'],('path','schema_version','event_sequence'))
            require(manifest['database']['path'] in files and not manifest['source_only'],'DB manifest mismatch.')
            self._verify_database_payload(prefix,manifest['database'],files)
        else:require(manifest['source_only'],'Missing database in full snapshot.')
        require(isinstance(manifest['git'],dict) and manifest['git'].get('state') in ('bundled','unborn','no_repository'),
                'Invalid Git snapshot state.')
        require((CONTROL_BUNDLE in files)==(manifest['git']['state']=='bundled'),'Git bundle inventory mismatch.')
        return manifest

    def verify(self,relative):
        return self._verify(relative)

    def restore(self,relative,*,destination):
        manifest=self.verify(relative)  # all byte/path/DB checks BEFORE target allocation
        parts=_parts(destination)
        require(len(parts)==3 and parts[:2]==['runtime','restores'],'Restore only into a new runtime/restores/<id>.')
        safe_name(parts[2]);target=self.workspace.path(destination)
        with self.workspace._writer():
            require(not os.path.lexists(target),'Restore destination already exists; never merge/overwrite.')
            self.workspace._parents(destination)
            target.mkdir()  # exclusive reservation
            for entry in manifest['files']:
                path=entry['path']
                restored_path='runtime/restore-information/git-history.bundle' if path==CONTROL_BUNDLE else path
                copied=_copy(self.workspace,relative+'/payload/'+path,self.workspace,destination+'/'+restored_path)
                require(copied==(entry['sha256'],entry['bytes']),'Payload changed during restore.')
            restored=Workspace(target)
            if manifest['database']:
                with Repository(restored,manifest['database']['path'],read_only=True) as repo:
                    repo.integrity_check()
                    for row in repo.db.execute('SELECT id FROM artifact_intents'):
                        status=repo.artifact_status(row[0])
                        require(status not in ('registered_missing','registered_changed'),'Restored artifact invalid.')
            review={'schema_version':1,'backup_id':manifest['id'],'restored_at':timestamp(),
                    'review_required':True,'resume_allowed':False,'database':manifest['database'],
                    'git_history_bundle':manifest['git']['state']=='bundled',
                    'notes':['No Git checkout or automatic job resume performed.',
                             'Recheck toolchain, credentials and process identity on this host.',
                             'Claim tokens/history are local evidence, not publication authorization.']}
            self.workspace._create(destination+'/runtime/restore-review.json',encode_json(review))
        return destination
