"""Consolidated scene plans, guarded allocation and bounded technical assembly.

No Preview/video generation, final rendering, arbitrary scripts or uploads.
"""
from pathlib import Path
import os
import shutil
import time
from uuid import uuid4

from .backup import _copy
from .blender import (Cancelled, binding, verify, settings, motions, capability)
from .configuration import decode_json, digest, encode_json, fields, require, strings, text
from .intake import Intake
from .projects import Project, Revision, Shot, Presentation, Output, ProjectSnapshot
from .repository import now
from .templates import Templates, construct
from .workflow import Workflow
from .mcp_contracts import ExecutionState, TransportFailure


def plan_value(value,build):
    fields(value,('schema_version','adapter','capability','template_manifest','settings','motion','budget','quality_checks','route_rationale'))
    require(type(value['schema_version']) is int and value['schema_version']==1,'Unsupported scene-plan contract.')
    require(value['adapter'] in ('template','object-reveal','procedural-orbit'),'Unsupported scene route; no ad-hoc scripts.')
    settings(value['settings'],build);motions(value['motion'],value['settings']['clip_kind']);text(value['route_rationale'])
    strings(value['quality_checks'],nonempty=True)
    require({'dependencies','periodic-state','reference-fidelity','preview-human-review'}<=set(value['quality_checks']),
            'Include required technical and later visual checks.')
    fields(value['budget'],('seconds','bytes'))
    require(type(value['budget']['seconds']) is int and 1<=value['budget']['seconds']<=60,'Technical smoke time budget is 1–60 seconds total.')
    require(type(value['budget']['bytes']) is int and 16*1024*1024<=value['budget']['bytes']<=10*1024**3,'Invalid local technical test disk budget.')


class ScenePlans:
    def __init__(self,repo,runner):
        self.repo=repo;self.ws=repo.workspace;self.intake=Intake(repo);self.runner=runner
        self.templates=Templates(self.ws,runner)

    def _validate(self,value,request_id):
        require(self.runner is not None,'Blender unavailable; production scene plan cannot be certified.')
        fields(value,('schema_version','adapter','capability','template_manifest','settings','motion','budget','quality_checks','route_rationale'))
        build=capability(self.ws,value['capability'],self.runner);plan_value(value,build)
        bindings=self.intake.production_bindings(request_id)
        concept=decode_json(self.ws.read_bytes(bindings['concept']['path']))
        require(value['settings']['clip_kind']==concept['clip_kind'],'Plan clip type differs from confirmed concept.')
        source=None
        if value['adapter']=='template':
            require(concept['route']=='template' and value['template_manifest'] is not None,'Template route was not proposed.')
            source=self.templates.load(value['template_manifest'])
            require(source['build']==build and source['tool']==self.runner.identity(),'Template/build compatibility requires a new smoke review.')
            expected={m['object']:m for m in source['definition']['motion']}
            require({m['object'] for m in value['motion']}==expected.keys(),'Template control membership differs.')
            for motion in value['motion']:
                default=expected[motion['object']]
                require(all(motion[k]==default[k] for k in ('object','kind','axis')),'Unsupported template control override.')
                for key,pair in source['definition']['parameters'][motion['object']].items():
                    require(pair[0]<=motion[key]<=pair[1],'Parameter exceeds approved template bounds.')
        else:
            require(concept['route']=='procedural' and value['template_manifest'] is None,'Never substitute a procedural route for a missing template.')
            expected=('SVS_Subject','reveal',2) if value['adapter']=='object-reveal' else ('SVS_Pivot','rotation',2)
            require(len(value['motion'])==1 and tuple(value['motion'][0][k] for k in ('object','kind','axis'))==expected,
                    'Probe adapter needs its declared built-in control.')
            require(value['adapter']!='object-reveal' or value['settings']['clip_kind']=='start-end','Reveal probe requires start-end timing.')
        return build,bindings,source,concept

    def _lineage(self,concept,request_id):
        source=concept['source_concept_id'];group=request_id;project_id=None;revision_id=None
        if source:
            ancestor=self.intake._concept(source,current=False);group=ancestor['request_id']
            row=self.repo.db.execute('SELECT id,current_revision FROM projects WHERE request_id=?',(group,)).fetchone()
            if row:
                project_id,revision_id=row['id'],row['current_revision']
                collections=self.repo.snapshot(project_id,revision_id).project.collection_ids
                if collections:group=collections[0]
            else:
                while ancestor['source_id']:
                    ancestor=self.intake._concept(ancestor['source_id'],current=False);group=ancestor['request_id']
        return {'source_project_id':project_id,'source_revision_id':revision_id,'collection_ids':[group]}

    def propose(self,request_id,value):
        with self.ws._writer(),self.repo.transaction():
            build,bindings,source,concept=self._validate(value,request_id)
            plan={'schema_version':1,'request_id':request_id,'value':value,'bindings':bindings,
                  'tool':self.runner.identity(),'capability':binding(self.ws,value['capability']),
                  'template':binding(self.ws,value['template_manifest']) if source else None,'seed':concept['seed'],
                  'lineage':self._lineage(concept,request_id),
                  'periodicity':'phase=((frame-1) mod N)/N; deliver 1..N; N+1 is validation only',
                  'visual_validation':'deferred to Phase 4; no seamless/Preview approval claim'}
            path=self.intake._file(request_id,'scene-plans',str(uuid4())+'.json',encode_json(plan))
            self.intake._event(request_id,'scene_plan_proposed',{'path':path})
        return path

    def load(self,path):
        self.intake._verify_file(path);plan=decode_json(self.ws.read_bytes(path))
        fields(plan,('schema_version','request_id','value','bindings','tool','capability','template','seed','lineage','periodicity','visual_validation'))
        _,bindings,source,_=self._validate(plan['value'],plan['request_id'])
        verify(self.ws,plan['capability'])
        if plan['template']:verify(self.ws,plan['template'])
        fields(plan['lineage'],('source_project_id','source_revision_id','collection_ids'))
        if plan['lineage']['source_project_id'] is not None:
            self.repo.snapshot(plan['lineage']['source_project_id'],plan['lineage']['source_revision_id'])
        require(plan['tool']==self.runner.identity() and bindings==plan['bindings'],'Plan inputs/toolchain changed.')
        return plan,source

    def review_binding(self,path):
        plan,source=self.load(path)
        return digest(encode_json({'plan':binding(self.ws,path),'inputs':plan['bindings'],'tool':plan['tool'],
                'template_files':[i['artifact'] for i in source['files']] if source else []}))

    def approve(self,path,*,actor,reason,confirmed_binding):
        text(actor);text(reason)
        with self.ws._writer(),self.repo.transaction():
            require(self.review_binding(path)==confirmed_binding,'Stale consolidated-plan confirmation.')
            plan,_=self.load(path);bindings=plan['bindings'];reference=str(uuid4());approval=str(uuid4())
            # Combined human reference/consolidated-plan confirmation is allowed by the interview.
            self.repo.db.execute('INSERT INTO approvals VALUES(?,?,?,?,?,?)',
                (reference,plan['request_id'],'reference',actor,encode_json(bindings),now()))
            self.repo.db.execute('INSERT INTO approvals VALUES(?,?,?,?,?,?)',
                (approval,plan['request_id'],'plan',actor,encode_json({**bindings,'plan':{'path':path,'sha256':binding(self.ws,path)['sha256']}}),now()))
            receipt={'schema_version':1,'plan':binding(self.ws,path),'binding':confirmed_binding,'actor':actor,
                     'reason':reason,'reference_approval':reference,'plan_approval':approval}
            target=self.intake._file(plan['request_id'],'scene-plan-approvals',approval+'.json',encode_json(receipt))
            self.intake._event(plan['request_id'],'scene_plan_confirmed',{'path':target})
        return target

    def allocate(self,path,approval_path,*,slug):
        with self.ws._writer():
            self.intake._verify_file(approval_path);approval=decode_json(self.ws.read_bytes(approval_path))
            fields(approval,('schema_version','plan','binding','actor','reason','reference_approval','plan_approval'))
            require(approval['plan']==binding(self.ws,path) and approval['binding']==self.review_binding(path),'Approval differs from current plan.')
            plan,_=self.load(path);concept=decode_json(self.ws.read_bytes(plan['bindings']['concept']['path']));value=plan['value'];config=value['settings']
            shared=digest(encode_json(plan))
            prior=self.repo.db.execute('SELECT * FROM projects WHERE request_id=?',(plan['request_id'],)).fetchone()
            if prior:
                require(prior['reference_approval']==approval['reference_approval'] and prior['plan_approval']==approval['plan_approval'],
                        'Existing project belongs to different confirmations; use revision review.')
                model=self.repo.snapshot(prior['id']);p=model.project;r=model.revision
                require(r.number==1 and r.shared_sha256==shared and p.slug==slug and p.category_id==concept['category_id'],
                        'Cannot adopt a different project/revision/slug.')
                require(len(model.shots)==1 and (model.shots[0].frame_count,model.shots[0].fps_num,model.shots[0].fps_den)
                        ==(config['frames'],config['fps_num'],config['fps_den']),'Allocation/settings mismatch.')
            else:
                lineage={**plan['lineage'],'collection_ids':tuple(plan['lineage']['collection_ids'])}
                p=Project.new(slug,concept['category_id'],created_at=now(),subcategory_id=concept['subcategory_id'],
                              style_ids=tuple(concept['style_ids']),technique_ids=tuple(concept['technique_ids']),motion_ids=tuple(concept['motion_ids']),**lineage)
                r=Revision(str(uuid4()),p.id,1,None,shared,shared,digest(b'metadata-not-authored'),shared)
                shot=Shot(str(uuid4()),r.id,'start_end' if config['clip_kind']=='start-end' else 'loop',config['frames'],config['fps_num'],config['fps_den'],shared)
                presentation=Presentation(str(uuid4()),shot.id,'16:9','main',shared,digest(encode_json(config)),3840,2160)
                profile=digest(b'encoding-profile-awaits-later-phase')
                outputs=tuple(Output(str(uuid4()),presentation.id,w,h,'h264',profile) for w,h in ((3840,2160),(1920,1080)))
                model=ProjectSnapshot(p,r,(shot,),(presentation,),outputs)
                self.repo.register_project(model,request_id=plan['request_id'],reference_approval=approval['reference_approval'],plan_approval=approval['plan_approval'])
            flow=Workflow(self.repo)
            job=flow.enqueue(p.id,stage='scene',scope_id=r.id,inputs={**plan['bindings'],'plan':{'path':path,'sha256':binding(self.ws,path)['sha256']}},
                             parameters={'scene_plan':path,'assembly_contract':'phase-3-technical-v001'},versions={'adapter':'phase-3-v001','tool':digest(encode_json(plan['tool']))})
            for gate in ('reference','plan'):
                decision=self.repo.db.execute('SELECT 1 FROM workflow_decisions WHERE job_id=? AND gate=?',(job,gate)).fetchone()
                if decision:
                    require(flow._approved(flow.job(job),gate),'Existing gate rejected/stale; old approval cannot override it.')
                    continue
                flow.decide(job,gate=gate,actor=approval['actor'],decision='approved',
                            reason='Adopted exact combined plan approval '+approval['plan_approval'],confirmed_binding=flow.review_binding(job,gate))
        return {'project_id':p.id,'job_id':job,'scene_created':False,'reused_allocation':prior is not None}


class SceneExecutor:
    def __init__(self,repo,runner):
        self.repo=repo;self.ws=repo.workspace;self.runner=runner;self.plans=ScenePlans(repo,runner);self.flow=Workflow(repo)

    def execute(self,job_id):
        job=self.flow.job(job_id);require(job['stage']=='scene','Only scene assembly is authorized.')
        specification=decode_json(job['specification']);path=specification['parameters'].get('scene_plan')
        require(path is not None and specification['parameters'].get('assembly_contract')=='phase-3-technical-v001',
                'Scene job lacks an approved structured assembly contract.')
        plan,source=self.plans.load(path);require(job['status'] in ('queued','waiting_input'),'Resume explicitly before a new attempt.')
        require(specification['inputs']['plan']=={'path':path,'sha256':binding(self.ws,path)['sha256']},'Job/scene plan mismatch.')
        attempt=str(uuid4());model=self.repo.snapshot(job['project_id']);prefix=model.project.relative_dir+f'/revisions/r{model.revision.number:03d}/staging/'+attempt
        claim=self.flow.claim('scene-service',process_identity=prefix,job_id=job_id,lease_seconds=60)
        require(claim is not None,'Scene prerequisites/worker availability block execution.')
        token=claim['claim_token'];started=time.monotonic();heartbeat=[started]
        def tick(pid=None):
            active=self.flow._owned(job_id,token)
            if active['cancel_requested']:raise Cancelled()
            if time.monotonic()-started>=plan['value']['budget']['seconds']:raise OSError('Technical scene time budget exceeded.')
            if time.monotonic()-heartbeat[0]>5:self.flow.heartbeat(job_id,token,lease_seconds=60);heartbeat[0]=time.monotonic()
        try:
            if hasattr(self.runner,'begin_job'):
                self.runner.begin_job(job_id,attempt,job['input_key'])
            with self.ws._writer():
                tick()
                budget=plan['value']['budget'];estimated=16*1024*1024+6*sum(i['artifact']['bytes'] for i in source['files']) if source else 16*1024*1024
                require(estimated<=budget['bytes'] and shutil.disk_usage(self.ws.root).free>=estimated,'Insufficient approved/free disk budget.')
                proof=construct(self.ws,self.runner,prefix,source,plan['value']['settings'],plan['value']['motion'],plan['value']['adapter'],
                                tick=tick,timeout=budget['seconds'])
                tick();self.plans.load(path)
                actual=sum(p.stat().st_size for p in self.ws.path(prefix).rglob('*') if p.is_file())
                require(actual<=budget['bytes'],'Technical attempt exceeded storage budget; preserve for review.')
                final=model.project.relative_dir+f'/revisions/r{model.revision.number:03d}/scenes/'+attempt
                scene=self._register(job,proof['scene']['path'],final+'/scene.blend','scene','scene')
                if source:
                    for item in source['files']:
                        rel=item['relative'];self._register(job,prefix+'/source/'+rel,final+'/source/'+rel,'scene-dependency','dependency-'+digest(rel.encode())[:16])
                report={'schema_version':1,'kind':'scene-assembly-technical','proof':proof,'plan':binding(self.ws,path),
                        'visual':'review_required','scope':'Technical assembly only. Phase 4 reference-fidelity/temporal/Preview review pending.'}
                report_path=prefix+'/assembly-validation.json';self.ws._create(report_path,encode_json(report))
                report_id=self._register(job,report_path,final+'/assembly-validation.json','validation-report','scene-validation')
                tick()
                self.flow.record_checks(job_id,token,technical_pass=True,visual='review_required',report_artifact=report_id,outputs={'scene':scene})
                self.flow.finish(job_id,token)
            manifest=self.repo.publish_manifest(job['project_id'])
            return {'manifest':manifest,'job_id':job_id,'state':'succeeded','scene_artifact':scene,'visual_review':'pending-phase-4','proof':proof}
        except Cancelled:
            self.flow.acknowledge_cancel(job_id,token)
            return {'job_id':job_id,'state':'cancelled','attempt_preserved':True}
        except TransportFailure as error:
            if error.execution_state is ExecutionState.NOT_STARTED:
                self.flow.fail(job_id,token,reason='Typed MCP dispatch did not start; attempt retained.')
            # Started/unknown stays running until explicit bridge reconciliation.
            raise
        except BaseException:
            active=self.flow.job(job_id)
            if active['status']=='running' and active['claim_token']==token:self.flow.fail(job_id,token,reason='Scene assembly failed; preserve attempt and inspect local evidence.')
            raise
        finally:
            if hasattr(self.runner,'end_job'):self.runner.end_job()

    def _register(self,job,source,target,kind,role):
        item=binding(self.ws,source)
        intent=self.repo.begin_artifact(job['project_id'],revision_id=job['effective_revision'],kind=kind,relative=target,
            expected_sha256=item['sha256'],expected_bytes=item['bytes'],stage_key=job['input_key'],scope_kind=job['scope_kind'],scope_id=job['scope_id'],role=role)
        require(_copy(self.ws,source,self.ws,target)==(item['sha256'],item['bytes']),'Publication copy mismatch.')
        return self.repo.finalize_artifact(intent)


def readiness(ws,*,executable=None,repo=None,request_id=None):
    candidate=executable or shutil.which('blender')
    if candidate and not Path(candidate).is_absolute():candidate=shutil.which(candidate) or str(ws.path(candidate))
    available=bool(candidate and Path(candidate).is_file() and os.access(candidate,os.X_OK))
    blockers=[]
    if not available:blockers.append('blender_unavailable')
    state=None
    if request_id and repo:
        state=Intake(repo).status(request_id)['state']
        if state!='reference_verified':blockers.append('actual_reference_unverified')
    else:blockers.append('actual_request_reference_not_selected')
    masters=[];template_errors=[]
    root=ws.path('templates/blender')
    if root.is_dir():
        for path in root.glob('*/*/manifest.json'):
            relative=path.relative_to(ws.root).as_posix()
            try:Templates(ws).load(relative);masters.append(relative)
            except (ValueError,OSError):template_errors.append({'path':relative,'status':'invalid; inspect hashes/manifest'})
    if not masters:blockers.append('approved_template_unavailable_for_tunnel_route')
    return {'blender_available':available,'reference_state':state,'templates':masters,'template_errors':template_errors,'blockers':blockers,
            'actual_render_verified':False,'phase_3_accepted':False,
            'note':'Presence is not compatibility/render evidence; no tool installed or project initialized.'}
