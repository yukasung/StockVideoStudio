"""Single-machine Phase 5 delivery, verified frame recovery and human release.

Fixtures are injected only through Python, never exposed as a CLI production mode.
"""
from dataclasses import replace
import math
import shutil
import time
from uuid import uuid4

from .backup import _copy
from .blender import binding, verify, reserve, Cancelled
from .configuration import decode_json, digest, encode_json, fields, require, text
from .delivery import CONTRACT, DeliveryBackend, DeliveryProfiles, frame_info
from .previews import Previews
from .projects import Output
from .workflow import Workflow

REVIEW_FLAGS=('whole_clip','source_fidelity','color_and_gradients','no_artifacts','hd_comparison')


class Renders:
    def __init__(self,repo,backend=None):
        self.repo=repo;self.ws=repo.workspace;self.flow=Workflow(repo);self.backend=backend
        self.profiles=DeliveryProfiles(self.ws);self.files=Previews(repo)

    def select_profile(self,project_id,presentation_id,path):
        profile=self.profiles.load(path);model=self.repo.snapshot(project_id)
        p=next((p for p in model.presentations if p.id==presentation_id),None)
        require(p is not None and p.aspect=='16:9' and [p.render_width,p.render_height]==profile['native'],'Profile differs from native presentation.')
        sha=binding(self.ws,path)['sha256'];outputs=list(model.outputs)
        require(all(o.presentation_id!=p.id or [o.width,o.height] in (profile['native'],profile['hd']) for o in outputs),'Additional output profiles require a separate delivery strategy.')
        for size in (profile['native'],profile['hd']):
            matches=[o for o in outputs if o.presentation_id==p.id and [o.width,o.height]==size]
            require(len(matches)<=1,'Select an unambiguous delivery output.')
            if matches:
                index=outputs.index(matches[0]);outputs[index]=replace(matches[0],codec='h264',container='mp4',profile_sha256=sha)
            else:outputs.append(Output(str(uuid4()),p.id,*size,'h264',sha))
        if tuple(outputs)==model.outputs:return model.revision.id
        revision=replace(model.revision,id=str(uuid4()),number=model.revision.number+1,parent_id=model.revision.id)
        after=replace(model,revision=revision,shots=tuple(replace(s,revision_id=revision.id) for s in model.shots),outputs=tuple(outputs))
        with self.ws._writer():self.flow.apply_revision(after,scopes_verified=True)
        return revision.id

    def _backend(self,profile):
        backend=self.backend or DeliveryBackend(self.ws)
        require((profile['scope']=='fixtures')==bool(getattr(backend,'is_fixture',False)),'Fixture and production adapters/profiles cannot be mixed.')
        return backend

    def _source(self,preview_id,profile):
        approved=Previews(self.repo).approved(preview_id);preview=self.flow.job(preview_id)
        self.flow._result_valid(preview);spec=decode_json(preview['specification'])
        conditions=approved['packet']['validation']['conditions']
        require(conditions['motion_blur'] is False and conditions['warmup_frames']==0,'Only stateless no-motion-blur/no-warmup rendering is enabled.')
        model=self.repo.snapshot(preview['project_id']);p=next(p for p in model.presentations if p.id==preview['scope_id'])
        shot=next(s for s in model.shots if s.id==p.shot_id)
        require([p.render_width,p.render_height]==profile['native'],'Native profile does not match approved presentation.')
        require(3<=shot.frame_count<=1800 and shot.duration<=60,'Initial delivery limit is 3–1800 frames, at most 60 seconds.')
        sha=digest(encode_json(profile))
        for size in (profile['native'],profile['hd']):
            require(any(o.presentation_id==p.id and [o.width,o.height]==size and o.profile_sha256==sha and o.codec=='h264' and o.container=='mp4' for o in model.outputs),'Select both delivery profiles before sampling.')
        scene=next(self.flow.job(dep) for dep in spec['dependencies'] if self.flow.job(dep)['stage']=='scene')
        scene_spec=decode_json(scene['specification']);scene_input=spec['inputs']['scene'];members=[]
        parent=scene_input['path'].rsplit('/',1)[0]
        for row in self.repo.db.execute('''SELECT a.id,i.path FROM artifacts a JOIN artifact_intents i ON i.id=a.id
                WHERE i.stage_key=? AND i.kind='scene-dependency' ''',(scene['input_key'],)).fetchall():
            self.flow._artifact(row['id'],scene)
            require(row['path'].startswith(parent+'/source/'),'Scene dependency outside registered scene bundle.')
            members.append({'relative':row['path'][len(parent)+1:],'artifact':binding(self.ws,row['path'])})
        settings=None
        if profile['scope']=='production':
            require(scene_spec['parameters'].get('assembly_contract')=='phase-3-technical-v001','Production requires the structured Phase 3 scene adapter.')
            plan=scene_spec['parameters']['scene_plan'];require(scene_spec['inputs']['plan']['sha256']==binding(self.ws,plan)['sha256'],'Scene plan changed.')
            plan_value=decode_json(self.ws.read_bytes(plan));settings=plan_value['value']['settings']
            capability=decode_json(self.ws.read_bytes(plan_value['capability']['path']))
            require(conditions['blender_build']==capability['result']['build']['build_hash'],'Preview Blender build differs from approved Scene.')
            require(all(conditions[k]==settings[k] for k in ('view_transform','look','exposure','fps_num','fps_den')),'Preview and saved Scene color/timing settings differ.')
            require(Previews(self.repo).status(preview_id)['production_preview_verified'],'Actual Preview approval required for production.')
        return model,p,shot,{'scene':scene_input,'members':sorted(members,key=lambda m:m['relative']),'settings':settings,'preview_job':preview_id}

    def sample_request(self,preview_id,profile_path):
        profile=self.profiles.load(profile_path);model,p,shot,source=self._source(preview_id,profile)
        backend=self._backend(profile);preview=self.flow.job(preview_id)
        if profile['scope']=='production':
            scene=next(self.flow.job(dep) for dep in decode_json(preview['specification'])['dependencies'] if self.flow.job(dep)['stage']=='scene')
            plan=decode_json(self.ws.read_bytes(decode_json(scene['specification'])['parameters']['scene_plan']))
            identity=backend.identity()['blender']
            require(identity['executable_sha256']==plan['tool']['executable_sha256'] and identity['scene_adapter']==plan['tool']['worker'] and identity['math']==plan['tool']['math'],'Blender build/adapters differ from approved Scene.')
        result=self.flow._result_valid(preview);item=self.repo._intent(result['preview'])
        return self.flow.enqueue(model.project.id,stage='sample',scope_id=p.id,inputs={'scene':source['scene'],'preview':{'path':item['path'],'sha256':item['expected_sha256']}},
            dependencies=[preview_id],parameters={'delivery_contract':CONTRACT,'profile':binding(self.ws,profile_path),'source':source,'backend':backend.identity()},versions={'delivery':CONTRACT})

    def _job(self,job_id,*,ready=True):
        job=self.flow.job(job_id);spec=decode_json(job['specification']);params=spec['parameters']
        require(job['stage'] in ('sample','render','convert') and params.get('delivery_contract')==CONTRACT,'Not a Phase 5 delivery job.')
        if ready:self.flow._ready(job)
        else:self.flow._verify_inputs(job)
        verify(self.ws,params['profile']);profile=self.profiles.load(params['profile']['path'])
        model=self.flow._snapshot(job)
        p_id=next(o.presentation_id for o in model.outputs if o.id==job['scope_id']) if job['stage']=='convert' else job['scope_id']
        p=next(p for p in model.presentations if p.id==p_id);shot=next(s for s in model.shots if s.id==p.shot_id)
        if job['stage']!='convert':
            _,_,_,source=self._source(params['source']['preview_job'],profile)
            require(source==params['source'],'Scene inputs/dependencies changed.')
        return job,spec,profile,model,p,shot

    def render_request(self,sample_id,*,seconds,bytes_limit):
        require(type(seconds) is int and seconds>0 and type(bytes_limit) is int and bytes_limit>0,'Explicit positive render budgets required.')
        sample,spec,profile,model,p,shot=self._job(sample_id)
        result=self.flow._result_valid(sample);estimate=self.repo._intent(result['estimate'])
        return self.flow.enqueue(model.project.id,stage='render',scope_id=p.id,inputs={**spec['inputs'],'estimate':{'path':estimate['path'],'sha256':estimate['expected_sha256']}},
            dependencies=[spec['parameters']['source']['preview_job'],sample_id],parameters={**spec['parameters'],'limits':{'seconds':seconds,'bytes':bytes_limit}},versions={'delivery':CONTRACT})

    def authorization(self,job_id):
        job,spec,profile,model,p,shot=self._job(job_id,ready=False);require(job['stage']=='render','Only render needs resource authorization.')
        estimate=decode_json(self.ws.read_bytes(spec['inputs']['estimate']['path']));limits=spec['parameters']['limits']
        gates={gate:self.flow.review_binding(job_id,gate) for gate in ('preview','budget')}
        return {'job_id':job_id,'estimate':estimate,'limits':limits,'within_budget':estimate['seconds']<=limits['seconds'] and estimate['bytes']<=limits['bytes'],
            'alternatives':['Reduce scene complexity and review a new Preview.','Select another quality profile and benchmark again.','Explicitly approve a larger budget.'],
            'binding':digest(encode_json({'gates':gates,'estimate':estimate,'limits':limits})),'gates':gates}

    def authorize(self,job_id,*,actor,reason,confirmed_binding):
        text(actor);text(reason)
        with self.ws._writer():
            packet=self.authorization(job_id);require(packet['binding']==confirmed_binding,'Stale Preview/budget confirmation.')
            require(packet['within_budget'],'Estimate exceeds budget; select an explicit alternative before rendering.')
            for gate,value in packet['gates'].items():self.flow.decide(job_id,gate=gate,actor=actor,decision='approved',reason=reason,confirmed_binding=value)
        return {'job_id':job_id,'authorized':True}

    def convert_request(self,render_id):
        render,spec,profile,model,p,shot=self._job(render_id);require(render['stage']=='render','Select native render.')
        result=self.flow._result_valid(render);video=self.repo._intent(result['video'])
        output=next(o for o in model.outputs if o.presentation_id==p.id and [o.width,o.height]==profile['hd'] and o.profile_sha256==spec['parameters']['profile']['sha256'])
        return self.flow.enqueue(model.project.id,stage='convert',scope_id=output.id,inputs={'video':{'path':video['path'],'sha256':video['expected_sha256']}},dependencies=[render_id],
            parameters={'delivery_contract':CONTRACT,'profile':spec['parameters']['profile'],'backend':{k:v for k,v in spec['parameters']['backend'].items() if k!='blender'},
                        'limits':spec['parameters']['limits']},versions={'delivery':CONTRACT})

    def _copy_source(self,params,root):
        source=params['source'];dest=root+'/source/scene.blend'
        original=binding(self.ws,source['scene']['path']);require(original['sha256']==source['scene']['sha256'],'Scene changed.')
        require(_copy(self.ws,original['path'],self.ws,dest)==(original['sha256'],original['bytes']),'Scene copy changed.')
        for member in source['members']:
            verify(self.ws,member['artifact']);item=member['artifact']
            require(_copy(self.ws,item['path'],self.ws,root+'/source/'+member['relative'])==(item['sha256'],item['bytes']),'Dependency copy changed.')
        return dest

    def _frame(self,job,index,path,prefix,profile,token):
        info=frame_info(self.ws,path,profile['native'])
        member=self.files._register(job,path,prefix+'/frame-'+uuid4().hex+'.png','render-frame','frame-'+str(index))
        self._record_frame(job,index,member['artifact_id'],info,prefix,token)
        return member['artifact_id']

    def _record_frame(self,job,index,artifact,info,prefix,token):
        report=self.files._json(job,prefix+'/frame-check-'+uuid4().hex+'.json',{'contract':CONTRACT,'input_key':job['input_key'],'index':index,
            'frame':artifact,'png':info,'technical':True},'validation-report','frame-check-'+str(index))
        self.flow.record_frame(job['id'],token,frame_index=index,artifact_id=artifact,report_artifact=report['artifact_id'])

    def _recover_frames(self,job,profile,prefix,token):
        reusable=self.flow.reusable_frames(job['id'])
        for index,artifact in list(reusable.items()):
            try:frame_info(self.ws,self.repo._intent(artifact)['path'],profile['native'])
            except (ValueError,OSError):reusable.pop(index)
        rows=self.repo.db.execute('''SELECT * FROM artifact_intents WHERE stage_key=? AND scope_id=? AND kind='render-frame' ORDER BY rowid DESC''',
                                  (job['input_key'],job['scope_id'])).fetchall()
        for row in rows:
            try:
                require(row['role'].startswith('frame-'),'Invalid frame role.');index=int(row['role'][6:])
                if index in reusable:continue
                info=frame_info(self.ws,row['path'],profile['native'])
                self.repo.finalize_artifact(row['id']);self.flow._artifact(row['id'],job)
                self._record_frame(job,index,row['id'],info,prefix,token);reusable[index]=row['id']
            except (ValueError,OSError):continue
        return reusable

    def run(self,job_id):
        job,spec,profile,model,p,shot=self._job(job_id);params=spec['parameters']
        require(job['status'] in ('queued','waiting_input'),'Explicitly resume stopped jobs before executing.')
        backend=self._backend(profile);identity_kind='media' if job['stage']=='convert' else 'render'
        require(backend.identity(identity_kind)==params['backend'],'Toolchain changed; new request and sample required.')
        limits=params.get('limits',{'seconds':180,'bytes':256*1024*1024})
        if job['stage']=='render':require(self.authorization(job_id)['within_budget'],'Render estimate exceeds budget.')
        process_prefix='runtime/jobs/delivery-'+uuid4().hex
        claim=self.flow.claim('delivery-service',process_identity=process_prefix,job_id=job_id,lease_seconds=60)
        require(claim is not None,'Delivery gates or single worker availability block execution.')
        token=claim['claim_token'];start=time.monotonic();heartbeat=[start];root=None;prefix=None;exported=[]
        def tick():
            current=self.flow._owned(job_id,token)
            if current['cancel_requested']:raise Cancelled()
            if time.monotonic()-start>limits['seconds']:raise OSError('Delivery time budget exhausted; preserve attempt.')
            if root is not None:
                actual=sum(f.stat().st_size for folder in (root,prefix) if folder and self.ws.path(folder).is_dir() for f in self.ws.path(folder).rglob('*') if f.is_file())+sum(self.ws.path(path).stat().st_size for path in exported)
                require(actual<=limits['bytes'],'Attempt storage budget exceeded; preserve attempt.')
            if time.monotonic()-heartbeat[0]>5:self.flow.heartbeat(job_id,token);heartbeat[0]=time.monotonic()
        try:
            with self.ws._writer():
                root=reserve(self.ws,process_prefix)
                require(shutil.disk_usage(self.ws.root).free>=limits['bytes'],'Insufficient free disk for approved attempt budget.')
                tick();prefix=model.project.relative_dir+'/renders/'+model.revision.label+'/'+uuid4().hex
                expected={'width':profile['native'][0],'height':profile['native'][1],'frames':shot.frame_count,'fps_num':shot.fps_num,'fps_den':shot.fps_den,'codec':'h264','pix_fmt':'yuv420p'}
                if job['stage']=='sample':
                    source=self._copy_source(params,root);samples=[]
                    for index in sorted({1,(shot.frame_count+1)//2,shot.frame_count}):
                        path=root+f'/sample-{index:06d}.png';started=time.monotonic()
                        backend.render_frame(source,root,path,index,params['source']['settings'],profile,tick=tick)
                        frame_info(self.ws,path,profile['native']);elapsed=max(.001,time.monotonic()-started)
                        sample=self.files._register(job,path,prefix+f'/sample-{index:06d}.png','sample-frame','sample-'+str(index))
                        samples.append({'index':index,'seconds':elapsed,'bytes':sample['bytes'],'frame':sample});tick()
                    require(backend.identity(identity_kind)==params['backend'],'Toolchain changed during sample.')
                    estimate={'contract':CONTRACT,'input_key':job['input_key'],'samples':samples,'frames':shot.frame_count,
                        'seconds':math.ceil(max(s['seconds'] for s in samples)*shot.frame_count*1.5+60),
                        'bytes':math.ceil(max(s['bytes'] for s in samples)*shot.frame_count*8+sum(i['artifact']['bytes'] for i in params['source']['members'])*2+16*1024*1024),
                        'memory':'unmeasured','uncertainty':'Three-frame sample plus safety margin; runtime guard still applies.','mode':'fixtures' if backend.is_fixture else 'real-tools'}
                    output=self.files._json(job,prefix+'/estimate.json',estimate,'render-estimate','estimate')
                    report=self.files._json(job,prefix+'/estimate-check.json',{'kind':'delivery-sample-technical','contract':CONTRACT,'input_key':job['input_key'],
                        'estimate':output,'visual':'review_required'},'validation-report','estimate-check')
                    tick()
                    self.flow.record_checks(job_id,token,technical_pass=True,visual='review_required',report_artifact=report['artifact_id'],outputs={'estimate':output['artifact_id']})
                    self.flow.finish(job_id,token)
                    return {'job_id':job_id,'state':'succeeded','estimate':estimate,'human_render_authorization':False}
                if job['stage']=='render':
                    reusable=self._recover_frames(job,profile,prefix,token);source=self._copy_source(params,root)
                    for index in range(1,shot.frame_count+1):
                        tick()
                        if index in reusable:continue
                        path=root+f'/render-{index:06d}.png';backend.render_frame(source,root,path,index,params['source']['settings'],profile,tick=tick);tick()
                        reusable[index]=self._frame(job,index,path,prefix,profile,token)
                    frames=[self.repo._intent(reusable[index])['path'] for index in range(1,shot.frame_count+1)]
                    for path in frames:frame_info(self.ws,path,profile['native'])
                    native_snapshot=[binding(self.ws,path) for path in frames]
                    video=root+'/native.mp4';backend.encode(frames,root,video,f'{shot.fps_num}/{shot.fps_den}',profile,tick=tick)
                    for member in native_snapshot:verify(self.ws,member)
                    size=profile['native']
                else:
                    source=spec['inputs']['video']['path'];original=binding(self.ws,source)
                    require(original['sha256']==spec['inputs']['video']['sha256'],'Native original changed.')
                    size=profile['hd'];require(size[0]<profile['native'][0],'Never upscale.')
                    expected.update(width=size[0],height=size[1]);video=root+'/hd.mp4'
                    backend.convert(source,root,video,size,profile,tick=tick);verify(self.ws,original)
                tick();validation=backend.inspect(video,root,expected,profile,tick=tick)
                require(validation.get('full_decode') is True and all(validation.get(k)==v for k,v in expected.items()),'Incomplete delivery decode/properties evidence.')
                require(validation.get('color')=={k:profile[k] for k in ('color_primaries','color_transfer','color_matrix','color_range')},'Wrong color/range evidence.')
                tick();require(backend.identity(identity_kind)==params['backend'],'Toolchain changed during delivery.')
                target=model.project.relative_dir+f'/exports/{model.project.slug}-{model.revision.label}-{size[0]}x{size[1]}-'+uuid4().hex+'.mp4'
                output=self.files._register(job,video,target,'delivery-video','video');exported.append(target)
                report=self.files._json(job,prefix+'/delivery-check.json',{'contract':CONTRACT,'input_key':job['input_key'],'video':output,'media':validation,
                    'mode':'fixtures' if backend.is_fixture else 'real-tools','visual':'review_required','original':original if job['stage']=='convert' else None},'validation-report','delivery-check')
                tick()
                self.flow.record_checks(job_id,token,technical_pass=True,visual='review_required',report_artifact=report['artifact_id'],outputs={'video':output['artifact_id']})
                with self.repo.transaction():self.flow._owned(job_id,token);self.flow._stop(job,'waiting_input','Human final video/color/loop comparison required.')
            return {'job_id':job_id,'state':'waiting_input','video':output,'report':report,'approved':False}
        except Cancelled:
            self.flow.acknowledge_cancel(job_id,token);return {'job_id':job_id,'state':'cancelled','attempt_preserved':True}
        except BaseException:
            current=self.flow.job(job_id)
            if current['status']=='running' and current['claim_token']==token:self.flow.fail(job_id,token,reason='Delivery attempt failed; preserve frames, originals and logs.')
            raise

    def packet(self,job_id):
        job,spec,profile,model,p,shot=self._job(job_id);require(job['stage'] in ('render','convert'),'No final delivery for sample job.')
        check=self.repo.db.execute('SELECT * FROM workflow_checks WHERE job_id=? ORDER BY id DESC LIMIT 1',(job_id,)).fetchone();require(check is not None and check['technical_pass']==1,'No technically verified delivery.')
        report=self.flow._artifact(check['report_artifact'],job);value=decode_json(self.ws.read_bytes(report['path']))
        require(value['contract']==CONTRACT and value['input_key']==job['input_key'],'Delivery report mismatch.')
        output=decode_json(check['outputs'])['video'];self.flow._artifact(output,job);member=value['video']
        require(member['artifact_id']==output,'Report differs from output.');verify(self.ws,{k:member[k] for k in ('path','sha256','bytes')})
        if value['original']:verify(self.ws,value['original'])
        packet={'job_id':job_id,'stage':job['stage'],'video':member,'report':binding(self.ws,report['path']),'validation':value,
            'clip_kind':shot.clip_kind,'outputs':{'video':output},'report_artifact':check['report_artifact']}
        packet['binding']=digest(encode_json(packet));return packet

    def review(self,job_id,*,actor,decision,reason,confirmed_binding,checklist):
        text(actor);text(reason);require(decision in ('approved','rejected'),'Invalid decision.')
        fields(checklist,(*REVIEW_FLAGS,'repeat_cycles'))
        require(all(type(checklist[k]) is bool for k in REVIEW_FLAGS) and type(checklist['repeat_cycles']) is int and checklist['repeat_cycles']>=0,'Explicit visual findings required.')
        with self.ws._writer():
            packet=self.packet(job_id);job=self.flow.job(job_id)
            require(job['status'] in ('waiting_input','failed','interrupted','succeeded'),'Wait for worker to stop before review.')
            require(confirmed_binding==packet['binding'],'Stale delivery review.')
            if decision=='approved':
                required=REVIEW_FLAGS if job['stage']=='convert' else REVIEW_FLAGS[:-1]
                require(all(checklist[k] for k in required),'Unresolved final visual findings.')
                require(packet['clip_kind']!='loop' or checklist['repeat_cycles']>=3,'Review at least three final encoded loop cycles.')
            receipt=self.files._json(job,packet['report']['path'].rsplit('/',1)[0]+'/human-review-'+uuid4().hex+'.json',
                {'job_id':job_id,'binding':confirmed_binding,'actor':actor,'decision':decision,'reason':reason,'checklist':checklist},'delivery-human-review','delivery-human-review')
        if decision=='approved':self.complete(job_id)
        return {'job_id':job_id,'decision':decision,'review_artifact':receipt['artifact_id']}

    def approved(self,job_id):
        packet=self.packet(job_id);job=self.flow.job(job_id)
        require(job['status'] not in ('cancelled','invalidated'),'Delivery cancelled or invalidated.')
        row=self.files._latest(job,'delivery-human-review')
        require(row is not None,'Final human delivery review missing.')
        self.flow._artifact(row['id'],job);review=decode_json(self.ws.read_bytes(row['path']))
        require(review['job_id']==job_id and review['binding']==packet['binding'] and review['decision']=='approved','Final delivery review rejected/stale.')
        return packet,review

    def complete(self,job_id):
        packet,review=self.approved(job_id);job=self.flow.job(job_id)
        if job['status']=='succeeded':return 'succeeded'
        self.flow.resume(job_id,actor=review['actor'])
        claim=self.flow.claim('delivery-review',process_identity='review-'+uuid4().hex,job_id=job_id)
        require(claim is not None,'Completion prerequisites changed.')
        try:
            packet,_=self.approved(job_id)
            self.flow.record_checks(job_id,claim['claim_token'],technical_pass=True,visual='pass',report_artifact=packet['report_artifact'],outputs=packet['outputs'])
            self.flow.finish(job_id,claim['claim_token'])
        except BaseException:
            self.flow.fail(job_id,claim['claim_token'],reason='Delivery review completion interrupted; retain evidence.');raise
        return 'succeeded'

    def inventory(self,job_id):
        job,spec,profile,model,p,shot=self._job(job_id,ready=False);require(job['stage']=='render','Render frame inventory only.')
        frames=self.flow.reusable_frames(job_id)
        valid={}
        for index,artifact in frames.items():
            try:
                item=self.repo._intent(artifact);frame_info(self.ws,item['path'],profile['native']);valid[index]={'artifact_id':artifact,**binding(self.ws,item['path'])}
            except (ValueError,OSError):continue
        return {'job_id':job_id,'frames':valid,'missing':[i for i in range(1,shot.frame_count+1) if i not in valid]}
