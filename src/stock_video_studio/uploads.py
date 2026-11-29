"""Manual Adobe upload preparation. Historical SFTP code is retired/blocked."""

AUTOMATED_UPLOADS_ENABLED=False
import base64
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import time
from uuid import uuid4

from .backup import _copy
from .blender import binding, verify
from .configuration import decode_json, digest, encode_json, fields, identifier, require, text
from .metadata import Metadata, PlatformProfiles
from .previews import Previews
from .repository import now


def account_value(value):
    fields(value,('alias','host','port','host_key_sha256','user_sha256'))
    identifier(value['alias']);require(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9.-]+',value['host']) is not None and type(value['port']) is int and 1<=value['port']<=65535,'Invalid portal-provided SFTP endpoint.')
    try:require(len(base64.b64decode(value['host_key_sha256'],validate=True))==32,'Invalid host-key pin.')
    except (ValueError,TypeError):require(False,'Invalid host-key pin.')
    require(isinstance(value['user_sha256'],str) and re.fullmatch('[0-9a-f]{64}',value['user_sha256']) is not None,'Account username digest required.')
    return value


class UploadAccounts:
    def __init__(self,ws):self.ws=ws
    def propose(self,value):
        account_value(value);path='runtime/intake/upload-accounts/'+value['alias']+'/'+uuid4().hex+'.json'
        self.ws.create_bytes(path,encode_json({'platform':'adobe-stock','value':value,'enabled':False}));return path
    def enable(self,path,*,actor,reason,confirmed_binding):
        text(actor);text(reason);original=decode_json(self.ws.read_bytes(path));account_value(original['value'])
        require(original['enabled'] is False and binding(self.ws,path)['sha256']==confirmed_binding,'Confirm exact disabled account proposal and trusted host-key pin.')
        target='runtime/intake/upload-accounts/'+original['value']['alias']+'/'+uuid4().hex+'.json'
        self.ws.create_bytes(target,encode_json({**original,'enabled':True,'proposal':binding(self.ws,path),'actor':actor,'reason':reason}));return target
    def load(self,path):
        value=decode_json(self.ws.read_bytes(path));require(value['platform']=='adobe-stock' and value['enabled'] is True,'Upload account is disabled.')
        account_value(value['value']);verify(self.ws,value['proposal']);original=decode_json(self.ws.read_bytes(value['proposal']['path']))
        require(original=={'platform':'adobe-stock','enabled':False,'value':value['value']},'Account differs from confirmed proposal.');text(value['actor']);text(value['reason'])
        return value['value']


class CurlSFTP:
    """Existing curl with SFTP + SHA256 pin; credentials supplied through stdin only."""
    is_fixture=False
    def __init__(self,ws,credential_file=None,*,executable='curl'):
        self.ws=ws;self.credential_file=Path(credential_file).expanduser() if credential_file is not None else None
        require(self.credential_file is None or (self.credential_file.is_absolute() and not self.credential_file.resolve().is_relative_to(ws.root)),'Keep the credentials file outside the Git workspace.')
        candidate=Path(executable).expanduser();self.executable=candidate if candidate.is_absolute() else Path(shutil.which(executable) or '')
        require(self.executable.is_file(),'Existing curl unavailable; no installation.')
    def capability(self):
        try:
            result=subprocess.run([str(self.executable),'-q','--version'],capture_output=True,timeout=5,check=False)
            help_result=subprocess.run([str(self.executable),'-q','--help','all'],capture_output=True,timeout=5,check=False)
        except (OSError,subprocess.TimeoutExpired):raise OSError('curl capability check failed.') from None
        protocols=next((line.split(':',1)[1].split() for line in result.stdout.decode(errors='replace').splitlines() if line.startswith('Protocols:')),[])
        require(result.returncode==0 and 'sftp' in protocols and b'--hostpubsha256' in help_result.stdout,'curl lacks SFTP/host-key pin support; use manual Portal upload or an independently approved tool setup.')
        return hashlib.sha256(self.executable.read_bytes()).hexdigest()
    def upload(self,source,remote_name,account):
        require(AUTOMATED_UPLOADS_ENABLED,'Automatic/SFTP transfer is retired; upload manually in the Portal.')
        tool=self.capability();account_value(account)
        require(re.fullmatch(r'[a-z0-9-]{1,26}\.mp4',remote_name) is not None,'Unsafe remote name.')
        require(self.credential_file is not None,'External credential file required for an authorized transfer.')
        require(self.credential_file.stat().st_size<8192,'Invalid credential file.')
        if __import__('os').name!='nt':require(self.credential_file.stat().st_mode&0o077==0,'Credential file must be private to its owner.')
        try:
            credentials=decode_json(self.credential_file.read_bytes());fields(credentials,('user','password'))
            for value in credentials.values():require(isinstance(value,str) and 0<len(value)<=1024 and not any(c in value for c in '\r\n\x00'),'Invalid credential value.')
            require(':' not in credentials['user'] and digest(credentials['user'].encode())==account['user_sha256'],'Credentials do not match authorized account.')
        except (OSError,ValueError,KeyError):raise ValueError('Credential configuration rejected; no values are logged.') from None
        secret=(credentials['user']+':'+credentials['password']).replace('\\','\\\\').replace('"','\\"')
        config=('user = "'+secret+'"\n').encode()
        command=[str(self.executable),'-q','--config','-','--proto','=sftp','--proxy','','--hostpubsha256',account['host_key_sha256'],
            '--connect-timeout','15','--max-time','60','--silent','--upload-file',str(self.ws.path(source)),
            '--url',f"sftp://{account['host']}:{account['port']}/{remote_name}"]
        child=None
        try:
            preflight=command[:];index=preflight.index('--upload-file');del preflight[index:index+2];preflight.insert(index,'--head')
            child=subprocess.Popen(preflight,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            child.communicate(config,timeout=65)
            if child.returncode!=78:return {'transfer':'unknown','detail':'Remote name is not confirmed absent; no file transfer attempted.'}
            child=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            child.communicate(config,timeout=65)
            if child.returncode!=0:return {'transfer':'unknown','detail':'Transport did not confirm completion; reconcile in the Portal before any new upload.'}
            require(hashlib.sha256(self.executable.read_bytes()).hexdigest()==tool,'Upload tool changed.')
            return {'transfer':'completed','detail':'SFTP transport completed; Portal ingestion and final submission remain human-only.'}
        except (OSError,subprocess.TimeoutExpired):return {'transfer':'unknown','detail':'Transport outcome unknown; no automatic retry.'}
        finally:
            if child is not None and child.poll() is None:
                child.terminate()
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)


class Uploads:
    def __init__(self,repo,adapter=None,*,clock=time.time):
        self.repo=repo;self.ws=repo.workspace;self.adapter=adapter;self.clock=clock;self.files=Previews(repo);self.metadata=Metadata(repo)
    def _preparation(self,artifact):
        intent=self.repo._intent(artifact);require(intent['kind']=='local-preparation' and self.repo.artifact_status(artifact)=='registered_verified','Registered preparation required.')
        value=decode_json(self.ws.read_bytes(intent['path']));packet,_=self.metadata.approved(value['metadata_job'])
        require(value['status']=='platform_prepared' and value['platform']['id']=='adobe-stock' and value['metadata_binding']==packet['binding'],'Current Adobe preparation required.')
        verify(self.ws,value['platform']['profile'])
        PlatformProfiles(self.ws).check(value['platform']['profile']['path'],packet,value['disclosure'])
        for item in value['files'].values():verify(self.ws,{k:item[k] for k in ('path','sha256','bytes')})
        return value,packet
    def request(self,preparation_id,*,variant,account_path):
        prepared,packet=self._preparation(preparation_id);require(variant in ('native','hd'),'Select exactly one output.')
        account=UploadAccounts(self.ws).load(account_path);job=self.metadata.flow.job(prepared['metadata_job']);operation=uuid4().hex
        slug=self.repo.snapshot(job['project_id']).project.slug[:8].strip('-') or 'video'
        remote=slug+'-'+operation[:16]+'.mp4';prefix=self.repo.snapshot(job['project_id']).project.relative_dir+'/submissions/uploads/'+operation
        source=prepared['files'][variant]
        with self.ws._writer():
            snapshot=self.files._register(job,source['path'],prefix+'/'+remote,'upload-snapshot','upload-snapshot')
            request=self.files._json(job,prefix+'/request.json',{'operation':operation,'metadata_job':job['id'],'preparation':preparation_id,
                'variant':variant,'account':binding(self.ws,account_path),'account_alias':account['alias'],'file':snapshot,'original':source,
                'remote_name':remote,'scope':prepared['platform']['scope'],'enabled':False},'upload-request','upload-request')
        return request['artifact_id']
    def packet(self,request_id,*,readiness=True):
        intent=self.repo._intent(request_id);require(intent['kind']=='upload-request' and self.repo.artifact_status(request_id)=='registered_verified','Unknown/changed upload request.')
        value=decode_json(self.ws.read_bytes(intent['path']))
        if not readiness:
            prep=self.repo._intent(value['preparation']);require(self.repo.artifact_status(value['preparation'])=='registered_verified','Preparation ledger changed.')
            prepared=decode_json(self.ws.read_bytes(prep['path']))
            return {'request_id':request_id,'value':value,'account':None,'binding':digest(encode_json({'request':binding(self.ws,intent['path']),'metadata_binding':prepared['metadata_binding']}))}
        prepared,metadata=self._preparation(value['preparation'])
        require(prepared['metadata_job']==value['metadata_job'] and prepared['files'][value['variant']]==value['original'],'Upload preparation changed.')
        for key in ('file','original'):verify(self.ws,{k:value[key][k] for k in ('path','sha256','bytes')})
        verify(self.ws,value['account']);account=UploadAccounts(self.ws).load(value['account']['path'])
        return {'request_id':request_id,'value':value,'account':account,'binding':digest(encode_json({'request':binding(self.ws,intent['path']),'metadata_binding':metadata['binding']}))}
    def _events(self,packet):
        job=self.metadata.flow.job(packet['value']['metadata_job']);rows=self.repo.db.execute("SELECT i.path FROM artifacts a JOIN artifact_intents i ON i.id=a.id WHERE i.stage_key=? AND i.kind='upload-event' ORDER BY a.rowid",(job['input_key'],)).fetchall();result=[]
        for row in rows:
            event=decode_json(self.ws.read_bytes(row['path']))
            if event['request_id']==packet['request_id']:
                require(self.repo.file_fingerprint(row['path'])[0]==self.repo.db.execute('SELECT expected_sha256 FROM artifact_intents WHERE path=?',(row['path'],)).fetchone()[0],'Upload event changed.');result.append(event)
        return result
    def _event(self,packet,state,**details):
        job=self.metadata.flow.job(packet['value']['metadata_job']);prefix=self.repo._intent(packet['request_id'])['path'].rsplit('/',1)[0]
        return self.files._json(job,prefix+'/event-'+uuid4().hex+'.json',{'request_id':packet['request_id'],'state':state,'at':now(),**details},'upload-event','upload-event')
    def status(self,request_id):
        packet=self.packet(request_id,readiness=False);events=self._events(packet);state=events[-1]['state'] if events else 'disabled'
        return {'request_id':request_id,'state':'unknown' if state=='sending' else state,'events':events,'submitted':any(e.get('human_submission_status') in ('submitted','accepted','rejected') for e in events),'automatic_retry':False}
    def authorize(self,request_id,*,actor,reason,confirmed_binding,expires_at,exclusive_session=False):
        text(actor);text(reason);require(exclusive_session is True,'Confirm no concurrent external writer for this unique remote filename; SFTP preflight is not atomic.')
        require(type(expires_at) in (float,int) and self.clock()<expires_at<=self.clock()+3600,'Approval expiry must be within one hour.')
        with self.ws._writer():
            packet=self.packet(request_id);require(packet['binding']==confirmed_binding,'Account/file/profile binding changed.')
            require(not self._events(packet),'One authorization per immutable upload request.')
            self._event(packet,'authorized',actor=actor,reason=reason,binding=confirmed_binding,expires_at=expires_at,exclusive_session=True)
        return self.status(request_id)
    def send(self,request_id):
        require(bool(getattr(self.adapter,'is_fixture',False)),'Automatic/SFTP upload is disabled by project policy; upload manually.')
        require(self.adapter is not None,'No upload adapter configured; disabled by default.')
        with self.ws._writer():
            packet=self.packet(request_id);events=self._events(packet);require(events and events[-1]['state']=='authorized','No matching unused upload authorization; never retry unknown/sent operations.')
            authorization=events[-1];require(authorization['binding']==packet['binding'] and self.clock()<authorization['expires_at'],'Upload approval expired/stale.')
            fixture=bool(getattr(self.adapter,'is_fixture',False));require((packet['value']['scope']=='fixtures')==fixture,'Fixture preparation cannot use a real transport.')
            # Commit uncertainty BEFORE the external call; crashes never cause a blind resend.
            self._event(packet,'sending',binding=packet['binding'])
            try:
                result=self.adapter.upload(packet['value']['file']['path'],packet['value']['remote_name'],packet['account'])
                require(result.get('transfer') in ('completed','unknown'),'Unexpected transport result.')
                verify(self.ws,{k:packet['value']['file'][k] for k in ('path','sha256','bytes')})
                state='transferred_pending_portal' if result['transfer']=='completed' else 'unknown'
            except Exception:state='unknown'
            self._event(packet,state,receipt='Transport completion only; human Portal reconciliation required.',fixture=fixture)
        return self.status(request_id)
    def reconcile(self,request_id,*,actor,reason,confirmed_binding,outcome,evidence):
        text(actor);text(reason);require(outcome in ('uploaded','not_found','unknown'),'Invalid remote reconciliation outcome.');verify(self.ws,evidence)
        with self.ws._writer():
            packet=self.packet(request_id,readiness=False);require(packet['binding']==confirmed_binding and self.status(request_id)['state'] in ('unknown','transferred_pending_portal'),'No pending remote outcome to reconcile.')
            self._event(packet,outcome,actor=actor,reason=reason,evidence=evidence,binding=confirmed_binding)
        return self.status(request_id)

    def record_external_status(self,request_id,*,actor,reason,confirmed_binding,status,evidence):
        text(actor);text(reason);require(status in ('submitted','accepted','rejected'),'Only record a human-observed platform status.');verify(self.ws,evidence)
        with self.ws._writer():
            packet=self.packet(request_id,readiness=False);require(packet['binding']==confirmed_binding and self.status(request_id)['state']=='uploaded','Reconcile the uploaded file before recording human submission results.')
            self._event(packet,'uploaded',actor=actor,reason=reason,evidence=evidence,human_submission_status=status,external_action=False)
        return self.status(request_id)

    def csv(self,request_id):
        import csv
        from io import StringIO
        packet=self.packet(request_id);prepared,metadata=self._preparation(packet['value']['preparation'])
        stream=StringIO(newline='');writer=csv.writer(stream);writer.writerow(['Filename','Title','Keywords'])
        writer.writerow([packet['value']['remote_name'],metadata['title'],metadata['comma_keywords']])
        job=self.metadata.flow.job(prepared['metadata_job']);prefix=self.repo._intent(request_id)['path'].rsplit('/',1)[0]
        raw=stream.getvalue().encode('utf-8')
        with self.ws._writer():
            path=prefix+'/metadata-'+uuid4().hex+'.csv'
            artifact=self.repo.begin_artifact(job['project_id'],revision_id=job['effective_revision'],kind='adobe-csv',relative=path,
                expected_sha256=digest(raw),expected_bytes=len(raw),stage_key=job['input_key'],scope_kind=job['scope_kind'],scope_id=job['scope_id'],role='adobe-csv')
            self.ws._create(path,raw);self.repo.finalize_artifact(artifact)
            mapping=self.files._json(job,prefix+'/csv-mapping-'+uuid4().hex+'.json',{'remote_name':packet['value']['remote_name'],'metadata_binding':metadata['binding'],
                'csv':binding(self.ws,path),'portal_import':'human_only'},'adobe-csv-mapping','adobe-csv-mapping')
        return {'csv':{'artifact_id':artifact,**binding(self.ws,path)},'mapping':mapping}


class ManualUploads(Uploads):
    """Local packages and human-recorded outcomes; never invokes a transport."""
    def request(self,preparation_id,*,variant):
        prepared,metadata=self._preparation(preparation_id);require(variant in ('native','hd'),'Select one manually uploaded file.')
        job=self.metadata.flow.job(prepared['metadata_job']);operation=uuid4().hex
        slug=self.repo.snapshot(job['project_id']).project.slug[:8].strip('-') or 'video'
        filename=slug+'-'+operation[:16]+'.mp4'
        prefix=self.repo.snapshot(job['project_id']).project.relative_dir+'/submissions/manual/'+operation
        original=prepared['files'][variant]
        with self.ws._writer():
            snapshot=self.files._register(job,original['path'],prefix+'/'+filename,'manual-upload-copy','manual-upload-copy')
            record=self.files._json(job,prefix+'/package.json',{'metadata_job':job['id'],'preparation':preparation_id,'variant':variant,
                'file':snapshot,'original':original,'remote_name':filename,'metadata_binding':metadata['binding'],'platform':'adobe-stock',
                'mode':'manual-only','network_used':False},'manual-upload-package','manual-upload-package')
        return record['artifact_id']

    def packet(self,request_id,*,readiness=True):
        item=self.repo._intent(request_id)
        require(item['kind']=='manual-upload-package' and self.repo.artifact_status(request_id)=='registered_verified','Unknown/changed manual package.')
        value=decode_json(self.ws.read_bytes(item['path']))
        if readiness:
            prepared,metadata=self._preparation(value['preparation'])
            require(metadata['binding']==value['metadata_binding'] and prepared['files'][value['variant']]==value['original'],'Manual package stale; prepare a new reviewed package.')
            for member in (value['file'],value['original']):verify(self.ws,{k:member[k] for k in ('path','sha256','bytes')})
        return {'request_id':request_id,'value':value,'binding':binding(self.ws,item['path'])['sha256'],'mode':'manual-only','network_used':False}

    def status(self,request_id):
        result=super().status(request_id)
        if result['state']=='disabled':result['state']='manual_pending'
        result.update(mode='manual-only',network_used=False);return result

    def record(self,request_id,*,actor,reason,confirmed_binding,status,evidence):
        text(actor);text(reason);require(status in ('uploaded','not_uploaded','unknown','submitted','accepted','rejected'),'Invalid observed Portal status.')
        verify(self.ws,evidence)
        with self.ws._writer():
            packet=self.packet(request_id,readiness=False);require(packet['binding']==confirmed_binding,'Manual receipt belongs to another package.')
            if status in ('submitted','accepted','rejected'):require(self.status(request_id)['state']=='uploaded','Record the human upload before its submission/moderation result.')
            details={'actor':actor,'reason':reason,'evidence':evidence,'external_action':False,'binding':confirmed_binding}
            if status in ('submitted','accepted','rejected'):details['human_submission_status']=status
            self._event(packet,'uploaded' if status in ('submitted','accepted','rejected') else status,**details)
        return self.status(request_id)

    def send(self,*args,**kwargs):require(False,'Manual-only workflow has no send operation.')
    def authorize(self,*args,**kwargs):require(False,'Manual-only workflow needs no programmatic upload authorization.')
