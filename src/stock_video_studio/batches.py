"""Bounded, restartable local intake batches; existing service owns reservations."""
from uuid import uuid4
from .blender import binding, verify
from .configuration import decode_json, digest, encode_json, fields, require, text
from .intake import Intake, validate_concept
from .repository import now

TYPES=('tunnel-loop','wave-loop','particle-flow','floating-objects','radial-rotation','morphing','pattern-loop','smoke-and-energy','audio-waveform','transition-effects')


class Batches:
    def __init__(self,repo):self.repo=repo;self.ws=repo.workspace;self.intake=Intake(repo)
    def create(self,values,*,label):
        text(label);require(isinstance(values,list) and 1<=len(values)<=20,'Batch size is 1–20.')
        validated=[validate_concept(value,self.repo.catalog) for value in values]
        from .intake import normalized
        signatures=[digest(encode_json({k:normalized(x) for k,x in v['visual'].items()})) for v in validated]
        summaries=[normalized(v['summary']) for v in validated]
        require(len(signatures)==len(set(signatures)) and len(summaries)==len(set(summaries)),'Duplicate batch concepts; no requests reserved.')
        batch=self.repo.create_request('batch: '+label)
        with self.ws._writer():
            self.intake._file(batch,'batch','definition.json',encode_json({'id':batch,'label':label,'members':validated,'created_at':now()}))
        return batch
    def _definition(self,batch):
        path=f'runtime/intake/{batch}/batch/definition.json';self.intake._verify_file(path);return decode_json(self.ws.read_bytes(path))
    def _events(self,batch):
        rows=self.repo.db.execute('SELECT path FROM intake_files WHERE path LIKE ? ORDER BY rowid',(f'runtime/intake/{batch}/batch-events/%',)).fetchall()
        result=[]
        for row in rows:self.intake._verify_file(row['path']);result.append(decode_json(self.ws.read_bytes(row['path'])))
        return result
    def status(self,batch):
        definition=self._definition(batch);events=self._events(batch);members=[]
        for index,value in enumerate(definition['members']):
            history=[e for e in events if e['index']==index];item={'index':index,'state':'pending','concept':None,'request':None}
            for event in history:item.update(event)
            if item.get('concept') and item['state']!='cancelled':item['intake']=self.intake.status(item['request'])
            members.append(item)
        return {'batch_id':batch,'members':members,'automatic_production':False}
    def _event(self,batch,value):return self.intake._file(batch,'batch-events',uuid4().hex+'.json',encode_json(value))
    def cancel(self,batch,index,*,actor,reason):
        text(actor);text(reason)
        with self.ws._writer():
            status=self.status(batch);require(type(index) is int and 0<=index<len(status['members']),'Invalid batch member.')
            current=status['members'][index]
            project=self.repo.db.execute('SELECT id FROM projects WHERE request_id=?',(current['request'],)).fetchone() if current['request'] else None
            if project:
                from .workflow import Workflow
                flow=Workflow(self.repo)
                for row in self.repo.db.execute("SELECT id FROM workflow_jobs WHERE project_id=? AND status IN ('running','queued','waiting_input','failed','interrupted')",(project['id'],)).fetchall():flow.cancel(row['id'],actor=actor,reason=reason)
            self._event(batch,{**current,'index':index,'state':'cancelled','actor':actor,'reason':reason})
        return self.status(batch)
    def resume_member(self,batch,index,*,actor):
        text(actor)
        with self.ws._writer():
            members=self.status(batch)['members'];require(type(index) is int and 0<=index<len(members) and members[index]['state']=='cancelled','Not a cancelled batch member.')
            value=members[index];self._event(batch,{**value,'state':'waiting_reference' if value.get('concept') else 'pending','actor':actor})
        return self.status(batch)
    def step(self,batch):
        definition=self._definition(batch)
        # Each member operation uses existing locks/transactions. Never hold a writer while invoking Intake.propose.
        for member in self.status(batch)['members']:
            if member['state'] not in ('pending','reserved'):continue
            index=member['index'];request=member['request']
            if request is None:
                with self.ws._writer():
                    current=self.status(batch)['members'][index]
                    if current['state']!='pending':continue
                    request=self.repo.create_request('batch member '+str(index))
                    self._event(batch,{'index':index,'request':request,'concept':None,'state':'reserved'})
            existing=self.repo.db.execute('SELECT id FROM concepts WHERE request_id=? ORDER BY rowid DESC LIMIT 1',(request,)).fetchone()
            try:
                concept=existing['id'] if existing else self.intake.propose(request,definition['members'][index])
                state='waiting_reference'
            except (ValueError,OSError):concept=None;state='blocked'
            with self.ws._writer():
                current=self.status(batch)['members'][index]
                if current['state']!='cancelled':self._event(batch,{'index':index,'request':request,'concept':concept,'state':state})
        return self.status(batch)
    def retry(self,batch,index,*,actor):
        text(actor)
        with self.ws._writer():
            members=self.status(batch)['members'];require(type(index) is int and 0<=index<len(members) and members[index]['state']=='blocked','Only an explicitly blocked member may retry.')
            self._event(batch,{**members[index],'state':'reserved','actor':actor})
        return self.step(batch)

    def eligible(self,batch):
        from .workflow import Workflow
        flow=Workflow(self.repo);result=[]
        for member in self.status(batch)['members']:
            if member['state']=='cancelled' or member['request'] is None:continue
            project=self.repo.db.execute('SELECT id FROM projects WHERE request_id=?',(member['request'],)).fetchone()
            if project is None:continue
            for job in self.repo.db.execute("SELECT id FROM workflow_jobs WHERE project_id=? AND status='queued' ORDER BY rowid",(project['id'],)).fetchall():
                try:flow._ready(flow.job(job['id']))
                except (ValueError,OSError):continue
                result.append({'member':member['index'],'job_id':job['id'],'stage':flow.job(job['id'])['stage']})
        return {'eligible':result,'workers':1,'gates_waived':False}

    def run_one(self,batch,services):
        candidates=self.eligible(batch)['eligible']
        for candidate in candidates:
            if candidate['stage'] not in services:continue
            # Only the target service claims work, with its existing exact-job guard.
            try:return {'job':candidate,'result':services[candidate['stage']](candidate['job_id'])}
            except (ValueError,OSError):return {'job':candidate,'blocked':True,'reason':'Inspect retained service evidence; no gate or provider fallback.'}
        return {'job':None,'waiting_input':True}


class ExpansionLibrary:
    """Definitions are proposals; enabling requires a real per-template proof bundle."""
    def __init__(self,ws,repo=None):self.ws=ws;self.repo=repo
    def readiness(self):
        types=[]
        for kind in TYPES:
            versions=[];root=self.ws.path('runtime/intake/expansion/'+kind)
            if root.is_dir():
                for path in root.glob('*/accepted.json'):
                    relative=path.relative_to(self.ws.root).as_posix();record=decode_json(self.ws.read_bytes(relative));ready=False
                    try:
                        verify(self.ws,record['proposal'])
                        require(record['enabled'] is True and record['value']['id']==kind and relative==f"runtime/intake/expansion/{kind}/{record['value']['version']}/accepted.json",'Expansion type/version path mismatch.')
                        require(decode_json(self.ws.read_bytes(record['proposal']['path']))['value']==record['value'],'Accepted expansion differs from its proposal.')
                        for field in ('rights_evidence','compatibility','acceptance_evidence'):
                            for item in record['value'][field]:verify(self.ws,item)
                        if self.repo is not None:
                            from .previews import Previews
                            review=Previews(self.repo).approved(record['preview_job'])
                            ready=review['review']==record['preview_review'] and Previews(self.repo).status(record['preview_job'])['production_preview_verified']
                    except (ValueError,OSError):pass
                    versions.append({'path':relative,'enabled':ready})
            types.append({'id':kind,'enabled':any(v['enabled'] for v in versions),'versions':versions,
                'requires':'per-version compatibility, rights, actual Scene/Preview and loop/start-end evidence'})
        return {'types':types,'providers':{'api':'unconfigured; no paid fallback','comfyui':'unconfigured; no installation'},
            'legacy_migration':'separate inventory and authorization required'}
    def propose(self,value):
        fields(value,('id','version','clip_kind','techniques','cache_policy','rights_evidence','compatibility','acceptance_evidence'))
        from .configuration import version, strings
        require(value['id'] in TYPES and value['clip_kind'] in ('loop','start-end'),'Unknown expansion type/clip kind.');version(value['version']);strings(value['techniques'],nonempty=True)
        require(value['cache_policy'] in ('not-needed','bake-required'),'Declare simulation cache needs.')
        for key in ('rights_evidence','compatibility','acceptance_evidence'):
            require(isinstance(value[key],list),'Expected evidence list.')
            for item in value[key]:verify(self.ws,item)
        require(value['id']!='transition-effects' or value['clip_kind']=='start-end','Transitions cannot inherit a seamless loop label.')
        path=f"runtime/intake/expansion/{value['id']}/{value['version']}/proposal.json";self.ws.create_bytes(path,encode_json({'value':value,'status':'review_required','enabled':False}));return path

    def approve(self,path,*,scene_job,preview_job,actor,reason,confirmed_binding):
        from .workflow import Workflow
        from .previews import Previews
        from .templates import Templates
        text(actor);text(reason);require(self.repo is not None,'Acceptance needs the actual project repository.')
        record=decode_json(self.ws.read_bytes(path));value=record['value']
        require(path==f"runtime/intake/expansion/{value['id']}/{value['version']}/proposal.json",'Select the immutable per-type proposal path.')
        require(binding(self.ws,path)['sha256']==confirmed_binding and record['enabled'] is False,'Confirm exact expansion proposal.')
        require(value['cache_policy']=='not-needed','Bake-dependent templates await a separately implemented/accepted bake executor.')
        flow=Workflow(self.repo);scene=flow.job(scene_job);preview=flow.job(preview_job);flow._result_valid(scene,historical=scene['status']=='invalidated');flow._result_valid(preview)
        review=Previews(self.repo).approved(preview_job);require(Previews(self.repo).status(preview_job)['production_preview_verified'],'Actual reviewed Preview required.')
        require(scene_job in decode_json(preview['specification'])['dependencies'],'Preview does not belong to selected Scene.')
        model=self.repo.snapshot(scene['project_id']);require(value['id'] in model.project.motion_ids,'Per-type acceptance cannot be borrowed from another motion.')
        shot=next(s for s in model.shots if s.id==next(p.shot_id for p in model.presentations if p.id==preview['scope_id']))
        require(shot.clip_kind==('start_end' if value['clip_kind']=='start-end' else 'loop'),'Clip policy differs from tested output.')
        for key in ('rights_evidence','compatibility','acceptance_evidence'):
            require(bool(value[key]),'Complete per-version rights/compatibility/acceptance evidence required.')
            for item in value[key]:verify(self.ws,item)
        plan=decode_json(self.ws.read_bytes(decode_json(scene['specification'])['parameters']['scene_plan']))
        require(plan['value']['template_manifest'] in [item['path'] for item in value['compatibility']],'Master compatibility evidence differs from actual tested Scene.')
        for item in value['compatibility']:Templates(self.ws).load(item['path'])
        result={'value':value,'proposal':binding(self.ws,path),'scene_job':scene_job,'preview_job':preview_job,'preview_review':review['review'],
                'enabled':True,'actor':actor,'reason':reason}
        target=path.rsplit('/',1)[0]+'/accepted.json';self.ws.create_bytes(target,encode_json(result));return target
