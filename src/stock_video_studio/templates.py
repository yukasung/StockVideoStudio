"""Read-only source intake and explicitly approved immutable template bundles."""
import os
from pathlib import Path
import stat
from uuid import uuid4

from .backup import _copy, _fingerprint, excluded
from .blender import binding, verify, reserve, settings, motions, capability, verify_smoke
from .catalogs import _hash
from .configuration import decode_json, digest, encode_json, fields, identifier, require, text, version
from .workspace import Workspace, _parts, _key, _linked


def definition(value,build):
    fields(value,('schema_version','id','version','settings','motion','parameters','loop_strategy'))
    require(type(value['schema_version']) is int and value['schema_version']==1,'Unsupported template definition.')
    identifier(value['id']);version(value['version']);text(value['loop_strategy'])
    settings(value['settings'],build);motions(value['motion'],value['settings']['clip_kind'])
    require(isinstance(value['parameters'],dict),'Parameter schema required.')
    expected={m['object'] for m in value['motion']}
    require(set(value['parameters'])==expected,'Expose bounds for each declared control.')
    for motion in value['motion']:
        bounds=value['parameters'][motion['object']];fields(bounds,('base','amplitude','cycles'))
        for key,pair in bounds.items():
            require(isinstance(pair,list) and len(pair)==2 and all(type(n) in (int,float) for n in pair)
                    and pair[0]<=motion[key]<=pair[1] and -1000<=pair[0]<=pair[1]<=1000,'Invalid parameter bounds.')
            if key=='cycles':require(all(type(n) is int for n in pair) and 1<=pair[0]<=pair[1]<=20,'Invalid harmonic bounds.')
    return decode_json(encode_json(value))


class Templates:
    def __init__(self,workspace,runner=None):self.ws=workspace;self.runner=runner

    def import_source(self,source_root,manifest,*,allow_external=False):
        fields(manifest,('schema_version','entrypoint','files','rights_status','rights_evidence'))
        require(type(manifest['schema_version']) is int and manifest['schema_version']==1,'Unsupported source manifest.')
        text(manifest['rights_evidence']);require(manifest['rights_status'] in ('confirmed','unresolved'),'Unknown rights status.')
        _parts(manifest['entrypoint']);require(Path(manifest['entrypoint']).suffix.casefold()=='.blend','Source needs an actual .blend entrypoint.')
        require(isinstance(manifest['files'],list) and bool(manifest['files']),'Explicit file inventory required.')
        root=Path(source_root)
        if not root.is_absolute():root=self.ws.path(root.as_posix())
        for parent in (root,*root.parents):
            if os.path.lexists(parent):require(not _linked(parent),'Linked source tree forbidden.')
        require(root.is_dir(),'Source root missing.')
        if root.is_relative_to(self.ws.root):root=self.ws.path(root.relative_to(self.ws.root).as_posix())
        else:require(allow_external is True,'Authorize read-only external source intake explicitly.')
        # A marker-only reader handles authorized external roots without requiring workspace markers there.
        reader=object.__new__(Workspace);reader.root=root.resolve()
        selected={};portable=set()
        for item in manifest['files']:
            fields(item,('path','sha256','rights_evidence'),('ai_use',));_parts(item['path']);_hash(item['sha256']);text(item['rights_evidence'])
            require(not excluded(item['path']) and Path(item['path']).suffix.casefold() not in ('.py','.exe','.dll','.sh'),
                    'Credentials/executables are not source assets.')
            require(_key(item['path']) not in portable,'Duplicate/colliding source path.')
            portable.add(_key(item['path']));path=reader.path(item['path'])
            require(path.is_file() and stat.S_ISREG(path.lstat().st_mode),'Missing/nonregular source asset.')
            actual,size=_fingerprint(reader,item['path']);require(actual==item['sha256'],'Source inventory hash mismatch.')
            ai_use=item.get('ai_use','unknown');require(ai_use in ('unknown','not-ai-generated','ai-generated'),'Invalid asset AI evidence.')
            selected[item['path']]={**item,'bytes':size,'ai_use':ai_use}
        require(manifest['entrypoint'] in selected,'Entry point is absent from file inventory.')
        with self.ws._writer():
            prefix=reserve(self.ws,'assets/intake/tunnel-source-'+uuid4().hex)
            files=[]
            for path,item in selected.items():
                copied=_copy(reader,path,self.ws,prefix+'/source/'+path)
                require(copied==(item['sha256'],item['bytes']) and _fingerprint(reader,path)==copied,'Source changed during intake.')
                files.append({**item,'copy':binding(self.ws,prefix+'/source/'+path)})
            record={**manifest,'files':files,'prefix':prefix,'source_originals':'read-only; locations supplied by operator'}
            self.ws._create(prefix+'/intake.json',encode_json(record))
        return prefix+'/intake.json'

    def intake(self,path):
        require(path.startswith('assets/intake/') and path.endswith('/intake.json'),'Expected immutable intake record.')
        record=decode_json(self.ws.read_bytes(path))
        fields(record,('schema_version','entrypoint','files','rights_status','rights_evidence','prefix','source_originals'))
        require(path==record['prefix']+'/intake.json','Intake prefix mismatch.')
        for item in record['files']:
            require(item['copy']['path']==record['prefix']+'/source/'+item['path'],'Intake file outside source root.')
            verify(self.ws,item['copy'])
        return record

    def inventory(self,intake_path,capability_path):
        require(self.runner is not None,'Blender unavailable; source remains unverified.')
        capability(self.ws,capability_path,self.runner);source=self.intake(intake_path)
        with self.ws._writer():
            prefix=reserve(self.ws,'runtime/jobs/source-inventory-'+uuid4().hex)
            receipt=self.runner.run({'action':'inspect','attempt_root':str(self.ws.path(prefix)),
                'report':str(self.ws.path(prefix+'/blender-inventory.json')),
                'source_root':str(self.ws.path(source['prefix']+'/source')),
                'source':str(self.ws.path(source['prefix']+'/source/'+source['entrypoint']))})
            self.intake(intake_path)
            path=prefix+'/inventory.json';self.ws._create(path,encode_json(receipt))
        return {'inventory':path,'properties':receipt['result']['inventory'],'verified':False}

    def inspect(self,intake_path,value,capability_path):
        require(self.runner is not None,'Blender unavailable; source remains unverified.')
        build=capability(self.ws,capability_path,self.runner);value=definition(value,build);source=self.intake(intake_path)
        with self.ws._writer():
            prefix=reserve(self.ws,'runtime/jobs/template-inspection-'+uuid4().hex)
            request={'action':'inspect','attempt_root':str(self.ws.path(prefix)),
                     'report':str(self.ws.path(prefix+'/inspection.json')),
                     'source_root':str(self.ws.path(source['prefix']+'/source')),
                     'source':str(self.ws.path(source['prefix']+'/source/'+source['entrypoint']))}
            result=self.runner.run(request)
            observed=result['result']['inventory']
            require(set(observed['dependencies'])<=set(item['path'] for item in source['files']),
                    'Blender dependency absent from the explicit licensed inventory.')
            require(observed['camera'] is not None and not observed['drivers'] and not observed['simulation'] and not observed.get('autoexec_failed',False) and not observed.get('external_output_nodes',[]),'Unsafe/incomplete source scene.')
            require({m['object'] for m in value['motion']}<=set(observed['objects']),'Declared template controls absent.')
            require(set(observed['animated_blocks'])<={m['object'] for m in value['motion']},'Unaccounted animation in source.')
            # Disposable construction + relocation smoke proves the adapter without saving to intake/master.
            built=construct(self.ws,self.runner,prefix+'/test',source,value['settings'],value['motion'],'template')
            record={'schema_version':1,'source':binding(self.ws,intake_path),'definition':value,
                    'capability':binding(self.ws,capability_path),'inspection':result,'proof':built,
                    'tool':self.runner.identity(),'status':'technical_review_required'}
            path=prefix+'/review.json';self.ws._create(path,encode_json(record))
        return path

    def review_binding(self,path):
        record=decode_json(self.ws.read_bytes(path))
        fields(record,('schema_version','source','definition','capability','inspection','proof','tool','status'))
        source=self.intake(verify(self.ws,record['source']).relative_to(self.ws.root).as_posix())
        verify(self.ws,record['capability']);verify(self.ws,record['inspection']['report'])
        proof=record['proof']
        for item in (proof['scene'],proof['build']['report'],proof['smoke']['report'],*proof['images']):verify(self.ws,item)
        require(record['tool']==self.runner.identity() if self.runner else False,'Re-probe the current toolchain before promotion.')
        require(record['inspection']['result']==decode_json(self.ws.read_bytes(record['inspection']['report']['path'])),
                'Inspection receipt mismatch.')
        definition(record['definition'],capability(self.ws,record['capability']['path'],self.runner))
        verify_smoke(self.ws,proof['smoke'],proof['relocation'],record['definition']['settings'])
        return digest(encode_json({'review':binding(self.ws,path),'source_files':[i['copy'] for i in source['files']]}))

    def promote(self,path,*,actor,reason,confirmed_binding):
        text(actor);text(reason)
        with self.ws._writer():
            require(confirmed_binding==self.review_binding(path),'Stale template approval.')
            record=decode_json(self.ws.read_bytes(path));source=self.intake(record['source']['path']);value=record['definition']
            require(source['rights_status']=='confirmed','Resolve source rights before library promotion.')
            prefix='templates/blender/'+value['id']+'/'+value['version'];reserve(self.ws,prefix)
            files=[]
            for item in source['files']:
                # Narrow master-publishing exception: absent version only, still path/link guarded.
                target=prefix+'/source/'+item['path'];self.ws._parents(target);dest=self.ws.path(target)
                with self.ws.path(item['copy']['path']).open('rb') as incoming,dest.open('xb') as outgoing:
                    import shutil
                    shutil.copyfileobj(incoming,outgoing,1024*1024);outgoing.flush();os.fsync(outgoing.fileno())
                copied=binding(self.ws,target)
                require((copied['sha256'],copied['bytes'])==(item['sha256'],item['bytes']),'Master copy mismatch.')
                files.append({'relative':item['path'],'artifact':copied,'rights_evidence':item['rights_evidence'],'ai_use':item['ai_use']})
            manifest={'schema_version':1,'status':'approved','definition':value,'entrypoint':source['entrypoint'],
                      'files':files,'tool':record['tool'],'build':record['inspection']['result']['build'],
                      'rights_evidence':source['rights_evidence'],'review':binding(self.ws,path),
                      'approval':{'actor':actor,'reason':reason,'binding':confirmed_binding},'prefix':prefix}
            manifest_path=prefix+'/manifest.json'
            with self.ws.path(manifest_path).open('xb') as output:output.write(encode_json(manifest));output.flush();os.fsync(output.fileno())
        return manifest_path

    def load(self,path):
        require(path.startswith('templates/blender/') and path.endswith('/manifest.json'),'Expected versioned template manifest.')
        manifest=decode_json(self.ws.read_bytes(path))
        fields(manifest,('schema_version','status','definition','entrypoint','files','tool','build','rights_evidence','review','approval','prefix'))
        value=definition(manifest['definition'],manifest['build'])
        prefix='templates/blender/'+value['id']+'/'+value['version']
        require(manifest['prefix']==prefix and path==prefix+'/manifest.json' and manifest['status']=='approved','Invalid master location/status.')
        require(manifest['entrypoint'] in {i['relative'] for i in manifest['files']},'Master entry point missing.')
        for item in manifest['files']:
            require(item['artifact']['path']==prefix+'/source/'+item['relative'],'Master member outside immutable version.')
            verify(self.ws,item['artifact'])
        return manifest


def construct(ws,runner,prefix,source,settings_value,motion,adapter,*,tick=None,timeout=30):
    """Caller holds workspace lock. Build then reopen a relocated independent copy."""
    reserve(ws,prefix)
    request={'action':'build','attempt_root':str(ws.path(prefix)),'report':str(ws.path(prefix+'/build-report.json')),
             'adapter':adapter,'settings':settings_value,'motion':motion,'output':str(ws.path(prefix+'/scene.blend'))}
    if source:
        for item in source['files']:
            original=item.get('copy',item.get('artifact'));relative=item.get('path',item.get('relative'))
            copied=_copy(ws,original['path'],ws,prefix+'/source/'+relative)
            require(copied==(original['sha256'],original['bytes']),'Dependency copy mismatch.')
        request.update(source_root=str(ws.path(prefix+'/source')),source=str(ws.path(prefix+'/source/'+source['entrypoint'])))
    build=runner.run(request,tick=tick,timeout=timeout)
    verify(ws,build['report'])
    require(build['result']==decode_json(ws.read_bytes(build['report']['path'])),'Build report/receipt mismatch.')
    require(build['result']['configured']==settings_value and build['result']['scene']==request['output'],'Saved scene/settings differ from plan.')
    scene=binding(ws,prefix+'/scene.blend');require(scene['bytes']>12,'Missing/empty scene.')
    # Reopen from a new location using copied dependencies, never source/master paths.
    relocation=prefix+'/relocated';reserve(ws,relocation)
    _copy(ws,scene['path'],ws,relocation+'/scene.blend')
    if source:
        for item in source['files']:
            relative=item.get('path',item.get('relative'));original=item.get('copy',item.get('artifact'))
            copied=_copy(ws,prefix+'/source/'+relative,ws,relocation+'/source/'+relative)
            require(copied==(original['sha256'],original['bytes']),'Relocated dependency mismatch.')
    smoke_root=relocation+'/smoke';reserve(ws,smoke_root)
    smoke=runner.run({'action':'smoke','attempt_root':str(ws.path(smoke_root)),
                     'report':str(ws.path(smoke_root+'/report.json')),'output':str(ws.path(smoke_root)),
                     'source':str(ws.path(relocation+'/scene.blend')),'source_root':str(ws.path(relocation)),
                     'settings':settings_value,'motion':motion},tick=tick,timeout=timeout)
    images=verify_smoke(ws,smoke,relocation,settings_value)
    return {'scene':scene,'build':build,'smoke':smoke,'images':images,'relocation':relocation}
