"""Phase 4 Preview packages and human review; actual generation is a handoff.

No missing scene is fabricated, no renderer installed and no final render started.
"""
from pathlib import Path
import time
from uuid import uuid4

from .backup import _copy
from .blender import binding, verify, reserve, Cancelled
from .configuration import decode_json, digest, encode_json, fields, require, text, version
from .preview_metrics import PreviewProfiles, METRIC, measure
from .preview_media import FFmpegInspector
from .reference_image import inspect_png, MAX_BYTES
from .workflow import Workflow
from .mcp_contracts import (BackendAction, BackendRequest, BlenderBackend,
                            ExecutionState, JsonObject, TransportFailure)

CONTRACT='phase-4-reviewed-preview-v001'
STILL_CONTRACT='phase-4-mcp-still-gate-v001'
STATE_KEYS=('transforms','camera','materials','lights','procedural_time','temporal_history')
HUMAN_FLAGS=('reference_fidelity','whole_clip','native_still','seam_slow','no_unwanted_text',
             'no_logos_watermarks','no_clipping_zfighting','acceptable_aliasing_banding','motion_quality','lighting_consistency')


class Previews:
    def __init__(self,repo,inspector=None):
        require(repo.db.execute('PRAGMA user_version').fetchone()[0]==3,'Preview services require schema 3.')
        self.repo=repo;self.ws=repo.workspace;self.flow=Workflow(repo);self.profiles=PreviewProfiles(self.ws);self.inspector=inspector

    def request(self,project_id,presentation_id,scene_job,profile_path,*,round_version='v001',require_still_gate=False):
        version(round_version);profile=self.profiles.load(profile_path);source=self.flow.job(scene_job)
        require(source['project_id']==project_id and source['stage']=='scene','Select a scene job in this project.')
        result=self.flow._result_valid(source);model=self.repo.snapshot(project_id)
        presentation=next((p for p in model.presentations if p.id==presentation_id),None)
        require(presentation is not None and presentation.aspect=='16:9','Only the selected MVP 16:9 presentation is enabled.')
        shot=next(s for s in model.shots if s.id==presentation.shot_id);conditions=profile['conditions']
        require(3<=shot.frame_count<=1800 and shot.duration<=60,'Preview metrics need 3–1800 frames and at most 60 seconds.')
        require((shot.fps_num,shot.fps_den)==(conditions['fps_num'],conditions['fps_den']),'Profile FPS differs from shot.')
        item=self.repo._intent(result['scene'])
        return self.flow.enqueue(project_id,stage='preview',scope_id=presentation_id,
            inputs={'scene':{'path':item['path'],'sha256':item['expected_sha256']}},dependencies=[scene_job],
            parameters={'preview_contract':CONTRACT,'profile':binding(self.ws,profile_path),'round':round_version,
                        'still_gate':STILL_CONTRACT if require_still_gate else None},
            versions={'validator':METRIC,'preview_contract':CONTRACT})

    def _job(self,job_id):
        job=self.flow.job(job_id);spec=decode_json(job['specification'])
        require(job['stage']=='preview' and spec['parameters'].get('preview_contract')==CONTRACT,'Not a Phase 4 Preview job.')
        self.flow._ready(job);verify(self.ws,spec['parameters']['profile'])
        profile=self.profiles.load(spec['parameters']['profile']['path'])
        model=self.flow._snapshot(job);p=next(p for p in model.presentations if p.id==job['scope_id'])
        shot=next(s for s in model.shots if s.id==p.shot_id)
        return job,spec,profile,model,p,shot

    def _latest(self,job,kind):
        return self.repo.db.execute('''SELECT a.id,i.path FROM artifacts a JOIN artifact_intents i ON i.id=a.id
            WHERE i.stage_key=? AND i.scope_id=? AND i.kind=? ORDER BY a.rowid DESC LIMIT 1''',
            (job['input_key'],job['scope_id'],kind)).fetchone()

    def _register(self,job,source,target,kind,role):
        item=binding(self.ws,source)
        intent=self.repo.begin_artifact(job['project_id'],revision_id=job['effective_revision'],kind=kind,relative=target,
            expected_sha256=item['sha256'],expected_bytes=item['bytes'],stage_key=job['input_key'],scope_kind=job['scope_kind'],scope_id=job['scope_id'],role=role)
        require(_copy(self.ws,source,self.ws,target)==(item['sha256'],item['bytes']),'Preview publication source changed.')
        self.repo.finalize_artifact(intent);return {'artifact_id':intent,**binding(self.ws,target)}

    def _json(self,job,path,value,kind,role):
        raw=encode_json(value)
        intent=self.repo.begin_artifact(job['project_id'],revision_id=job['effective_revision'],kind=kind,relative=path,
            expected_sha256=digest(raw),expected_bytes=len(raw),stage_key=job['input_key'],scope_kind=job['scope_kind'],scope_id=job['scope_id'],role=role)
        self.ws._create(path,raw);self.repo.finalize_artifact(intent)
        return {'artifact_id':intent,**binding(self.ws,path)}

    def publish(self,job_id,manifest):
        manifest=decode_json(encode_json(manifest))
        fields(manifest,('video','still','endpoint','scene_sha256','conditions','state_checks','producer','evidence'))
        text(manifest['producer']);text(manifest['evidence']);fields(manifest['state_checks'],STATE_KEYS)
        require(all(state in ('equal','different','unmeasured','not_applicable') for state in manifest['state_checks'].values()),'Invalid state coverage.')
        job,spec,profile,model,p,shot=self._job(job_id)
        require(job['status'] in ('queued','waiting_input'),'Resume explicitly or request a new Preview round.')
        require(manifest['scene_sha256']==spec['inputs']['scene']['sha256'] and manifest['conditions']==profile['conditions'],
                'Producer Scene/conditions differ from current Preview request.')
        require((manifest['endpoint'] is not None)==(shot.clip_kind=='loop'),'Loop requires diagnostic-only endpoint N+1.')
        if spec['parameters'].get('still_gate') is not None:
            PreviewStills(self.repo).approved(job_id)
        inspector=self.inspector or FFmpegInspector(self.ws)
        require(profile['scope']=='production' or getattr(inspector,'is_fixture',False),'Fixture calibration cannot validate production media.')
        attempt=uuid4().hex;process_prefix='runtime/jobs/preview-'+attempt
        claim=self.flow.claim('preview-validation',process_identity=process_prefix,job_id=job_id,lease_seconds=60)
        require(claim is not None,'Scene prerequisites or worker availability block Preview validation.')
        token=claim['claim_token'];started=time.monotonic();heartbeat=[started]
        def tick():
            current=self.flow._owned(job_id,token)
            if current['cancel_requested']:raise Cancelled()
            if time.monotonic()-started>60:raise OSError('Preview validation time budget exceeded.')
            if time.monotonic()-heartbeat[0]>5:self.flow.heartbeat(job_id,token,lease_seconds=60);heartbeat[0]=time.monotonic()
        try:
            with self.ws._writer():
                staging=reserve(self.ws,process_prefix)
                video_source=staging+'/source.mp4';source=binding(self.ws,manifest['video'])
                require(source['bytes']<=256*1024*1024,'Preview video too large.')
                require(self.ws.path(manifest['still']).stat().st_size<=MAX_BYTES,'Native still too large.')
                require(_copy(self.ws,manifest['video'],self.ws,video_source)==(source['sha256'],source['bytes']),'Video changed during copy.')
                staged={}
                for name in ('still','endpoint'):
                    if manifest[name] is not None:
                        require(self.ws.path(manifest[name]).stat().st_size<=MAX_BYTES,'Preview image too large.')
                        original=binding(self.ws,manifest[name]);staged[name]=staging+'/'+name+'.png'
                        require(_copy(self.ws,manifest[name],self.ws,staged[name])==(original['sha256'],original['bytes']),
                                'Preview image changed during snapshot.')
                expected={**profile['conditions'],'frames':shot.frame_count}
                decoded=inspector.inspect(video_source,staging+'/decode',expected,tick=tick)
                require(decoded['properties'].get('full_decode') is True and len(decoded['frames'])==shot.frame_count,'Missing full decode evidence.')
                for key in ('frames','fps_num','fps_den','width','height','codec','pix_fmt'):
                    require(decoded['properties'][key]==expected[key],'Decoded media differs from Preview request.')
                still=inspect_png(self.ws.read_bytes(staged['still']))
                require((still['width'],still['height'])==(p.render_width,p.render_height),'Native review still does not match delivery resolution.')
                metrics=measure(self.ws,decoded['frames'],staged.get('endpoint'),'loop' if shot.clip_kind=='loop' else 'start-end',profile['thresholds'],tick=tick)
                if shot.clip_kind=='loop':
                    for key,state in manifest['state_checks'].items():
                        if state=='different':metrics['technical']='fail';metrics['loop']='fail';metrics['flags'].append('nonperiodic_state:'+key)
                        elif state=='unmeasured':
                            metrics['flags'].append('unmeasured_state:'+key)
                            if metrics['technical']!='fail':metrics['loop']='review_required'
                tick()
                prefix=model.project.relative_dir+f'/previews/r{model.revision.number:03d}/'+p.id+'/'+attempt
                video=self._register(job,video_source,prefix+'/preview.mp4','preview-video','preview-video')
                still_item=self._register(job,staged['still'],prefix+'/native-still.png','preview-still','preview-still')
                frames=[self._register(job,path,prefix+f'/frames/{i:06d}.png','preview-frame','preview-frame-'+str(i))
                        for i,path in enumerate(decoded['frames'],1)]
                endpoint=self._register(job,staged['endpoint'],prefix+'/diagnostic-n-plus-one.png','preview-endpoint','preview-endpoint') if manifest['endpoint'] else None
                report=self._json(job,prefix+'/validation.json',{'schema_version':1,'metrics':metrics,'media':decoded['properties'],
                    'tools':decoded['tools'],'validation_mode':'fixtures' if getattr(inspector,'is_fixture',False) else 'real-media-tools','conditions':manifest['conditions'],'state_checks':manifest['state_checks'],
                    'producer':manifest['producer'],'evidence':manifest['evidence'],'visual':'review_required'},'validation-report','preview-validation')
                bundle=self._json(job,prefix+'/preview.json',{'schema_version':1,'contract':CONTRACT,'job_id':job_id,
                    'scene':spec['inputs']['scene'],'profile':spec['parameters']['profile'],'video':video,'still':still_item,
                    'frames':frames,'endpoint':endpoint,'report':report},'preview-bundle','preview')
                self.flow.record_checks(job_id,token,technical_pass=metrics['technical']=='pass',visual='review_required',
                                        report_artifact=report['artifact_id'],outputs={'preview':bundle['artifact_id']})
                with self.repo.transaction():
                    self.flow._owned(job_id,token);self.flow._stop(job,'waiting_input','Human Preview review required; no automatic approval.')
            return {'job_id':job_id,'bundle_artifact':bundle['artifact_id'],'state':'waiting_input','technical':metrics['technical'],'approved':False}
        except Cancelled:
            self.flow.acknowledge_cancel(job_id,token);return {'job_id':job_id,'state':'cancelled','attempt_preserved':True}
        except TransportFailure as error:
            if error.execution_state is ExecutionState.NOT_STARTED:
                self.flow.fail(job_id,token,reason='Typed MCP still dispatch did not start; attempt retained.')
            # Started/unknown stays running until explicit bridge reconciliation.
            raise
        except BaseException:
            current=self.flow.job(job_id)
            if current['status']=='running' and current['claim_token']==token:self.flow.fail(job_id,token,reason='Preview validation failed; retain attempt and inspect local evidence.')
            raise

    def packet(self,job_id):
        job,spec,profile,model,p,shot=self._job(job_id);item=self._latest(job,'preview-bundle')
        require(item is not None,'No Preview media package; renderer handoff remains waiting.')
        self.flow._artifact(item['id'],job);bundle=decode_json(self.ws.read_bytes(item['path']))
        fields(bundle,('schema_version','contract','job_id','scene','profile','video','still','frames','endpoint','report'))
        require(bundle['contract']==CONTRACT and bundle['job_id']==job_id and bundle['scene']==spec['inputs']['scene'] and
                bundle['profile']==spec['parameters']['profile'],'Preview package is stale/mismatched.')
        for member in (bundle['video'],bundle['still'],bundle['report'],*bundle['frames'],*([bundle['endpoint']] if bundle['endpoint'] else [])):
            self.flow._artifact(member['artifact_id'],job);verify(self.ws,{k:member[k] for k in ('path','sha256','bytes')})
        report=decode_json(self.ws.read_bytes(bundle['report']['path']))
        current_binding=digest(encode_json({'bundle':binding(self.ws,item['path']),
                     'scope':self.flow._scope_signature(model,'preview',job['scope_id'])}))
        source_context={}
        for dependency in spec['dependencies']:
            source_job=self.flow.job(dependency)
            if source_job['stage']=='scene':
                inputs=decode_json(source_job['specification'])['inputs']
                source_context={key:inputs[key] for key in ('concept','reference','plan')}
        return {'job_id':job_id,'bundle_artifact':item['id'],'bundle':bundle,'validation':report,'binding':current_binding,'source_context':source_context,
                'clip_kind':shot.clip_kind,'human_review_required':True,'seamless_automatically_verified':False}

    def review(self,job_id,*,actor,decision,reason,confirmed_binding,checklist,exceptions):
        text(actor);text(reason);require(decision in ('approved','rejected'),'Invalid human Preview decision.')
        fields(checklist,(*HUMAN_FLAGS,'repeat_cycles'))
        for key in HUMAN_FLAGS:require(type(checklist[key]) is bool,'Human findings must be explicit booleans.')
        require(type(checklist['repeat_cycles']) is int and checklist['repeat_cycles']>=0,'Invalid repeat-play evidence.')
        require(isinstance(exceptions,list),'Expected scoped exception list.')
        reasons={}
        for item in exceptions:
            fields(item,('flag','reason'));text(item['reason']);require(item['flag'] not in reasons,'Duplicate exception.');reasons[item['flag']]=item['reason']
        with self.ws._writer():
            packet=self.packet(job_id);job=self.flow.job(job_id)
            require(job['status'] not in ('cancelled','invalidated') and packet['binding']==confirmed_binding,'Preview confirmation stale or cancelled.')
            metrics=packet['validation']['metrics']
            if decision=='approved':
                require(job['status'] in ('waiting_input','failed','interrupted','succeeded'),'Wait for the Preview worker to stop.')
                require(metrics['technical']=='pass' and packet['validation']['media']['full_decode'] is True,'Technical failure cannot be waived.')
                required=HUMAN_FLAGS if packet['clip_kind']=='loop' else tuple(key for key in HUMAN_FLAGS if key!='seam_slow')
                require(all(checklist[key] for key in required),'Unresolved human visual findings.')
                require(packet['clip_kind']!='loop' or checklist['repeat_cycles']>=3,'Inspect at least three repeats at normal speed and the seam.')
                require(set(reasons)==set(metrics['flags']),'Resolve every flagged interpretation with a scoped reason; do not waive facts.')
            receipt={'schema_version':1,'job_id':job_id,'bundle_artifact':packet['bundle_artifact'],'binding':confirmed_binding,
                     'actor':actor,'decision':decision,'reason':reason,'checklist':checklist,'exceptions':exceptions}
            prefix=packet['bundle']['report']['path'].rsplit('/',1)[0]
            review=self._json(job,prefix+'/human-review-'+uuid4().hex+'.json',receipt,'preview-human-review','preview-human-review')
        if decision=='approved':self.complete(job_id)
        return {'review_artifact':review['artifact_id'],'decision':decision,'job_id':job_id}

    def approved(self,job_id):
        job=self.flow.job(job_id)
        require(job['status'] not in ('cancelled','invalidated'),'Preview was cancelled/invalidated.')
        packet=self.packet(job_id);row=self._latest(job,'preview-human-review')
        require(row is not None,'Preview has no human confirmation.')
        self.flow._artifact(row['id'],job);receipt=decode_json(self.ws.read_bytes(row['path']))
        require(receipt['job_id']==job_id and receipt['decision']=='approved' and receipt['binding']==packet['binding'] and
                receipt['bundle_artifact']==packet['bundle_artifact'] and packet['validation']['metrics']['technical']=='pass',
                'Preview confirmation rejected/stale or technical failure.')
        return {'review':binding(self.ws,row['path']),'receipt':receipt,'packet':packet}

    def complete(self,job_id):
        reviewed=self.approved(job_id);job=self.flow.job(job_id)
        if job['status']=='succeeded':return 'succeeded'
        require(job['status'] in ('waiting_input','failed','interrupted'),'Wait for active worker to stop before completing review.')
        self.flow.resume(job_id,actor=reviewed['receipt']['actor'])
        claim=self.flow.claim('preview-review-completion',process_identity='preview-review-'+uuid4().hex,job_id=job_id,lease_seconds=60)
        require(claim is not None,'Preview completion prerequisites changed.')
        try:
            packet=self.approved(job_id)['packet'];bundle=packet['bundle']
            self.flow.record_checks(job_id,claim['claim_token'],technical_pass=True,visual='pass',
                                    report_artifact=bundle['report']['artifact_id'],outputs={'preview':packet['bundle_artifact']})
            self.flow.finish(job_id,claim['claim_token'])
        except BaseException:
            self.flow.fail(job_id,claim['claim_token'],reason='Preview completion interrupted; preserve confirmed evidence.');raise
        return 'succeeded'

    def status(self,job_id):
        job=self.flow.job(job_id)
        result={'job_id':job_id,'state':job['status'],'approved':False,'production_preview_verified':False}
        try:
            approved=self.approved(job_id)
            profile=self.profiles.load(approved['packet']['bundle']['profile']['path'])
            result.update(approved=True,binding=approved['packet']['binding'],
                          production_preview_verified=profile['scope']=='production' and job['status']=='succeeded' and approved['packet']['validation']['validation_mode']=='real-media-tools')
        except (ValueError,OSError):pass
        return result


class PreviewStills:
    """Hash-bound still gate before a typed-MCP motion Preview handoff."""
    def __init__(self, repo, backend=None):
        self.repo=repo;self.ws=repo.workspace;self.flow=Workflow(repo)
        self.previews=Previews(repo);self.backend=backend

    def _job(self,job_id):
        job,spec,profile,model,p,shot=self.previews._job(job_id)
        require(spec['parameters'].get('still_gate')==STILL_CONTRACT,
                'Preview job does not require the typed MCP still gate.')
        return job,spec,model,p,shot

    def capture(self,job_id,*,frame=1):
        require(isinstance(self.backend,BlenderBackend),'Typed Blender backend required.')
        job,spec,model,p,shot=self._job(job_id)
        require(job['status'] in ('queued','waiting_input'),'Resume explicitly before a new still attempt.')
        require(type(frame) is int and 1<=frame<=shot.frame_count,'Still frame outside reviewed shot.')
        attempt=str(uuid4());root='runtime/jobs/preview-still-'+attempt
        claim=self.flow.claim('preview-still-service',process_identity=root,job_id=job_id,lease_seconds=60)
        require(claim is not None,'Preview still prerequisites/worker availability block execution.')
        token=claim['claim_token']
        try:
            with self.ws._writer():
                reserve(self.ws,root)
                scene=spec['inputs']['scene'];actual=binding(self.ws,scene['path'])
                require(actual['sha256']==scene['sha256'],'Preview Scene changed before still capture.')
                target=root+'/native-still.png'
                result=self.backend.execute(BackendRequest(
                    job_id,attempt,BackendAction.STILL,job['input_key'],
                    JsonObject.from_dict({'attempt_root':root,'source':actual,'output':target,
                                          'frame':frame,'width':p.render_width,
                                          'height':p.render_height}))).to_dict()
                image=inspect_png(self.ws.read_bytes(result['image']['path']))
                require((image['width'],image['height'])==(p.render_width,p.render_height),
                        'Typed MCP still dimensions differ from presentation.')
                prefix=model.project.relative_dir+f'/previews/stills/r{model.revision.number:03d}/'+p.id+'/'+attempt
                published=self.previews._register(job,result['image']['path'],prefix+'/native-still.png',
                                                  'preview-still-candidate','preview-still-candidate')
                packet=self.previews._json(job,prefix+'/still.json',{
                    'schema_version':1,'contract':STILL_CONTRACT,'job_id':job_id,
                    'scene':scene,'frame':frame,'image':published,
                    'scope':self.flow._scope_signature(model,'preview',job['scope_id'])},
                    'preview-still-packet','preview-still-packet')
                with self.repo.transaction():
                    self.flow._owned(job_id,token)
                    self.flow._stop(job,'waiting_input','Human still Preview review required before motion handoff.')
            return {'job_id':job_id,'packet_artifact':packet['artifact_id'],
                    'state':'waiting_input','approved':False}
        except BaseException:
            current=self.flow.job(job_id)
            if current['status']=='running' and current['claim_token']==token:
                self.flow.fail(job_id,token,reason='Typed MCP still capture failed; preserve attempt.')
            raise

    def packet(self,job_id):
        job,spec,model,p,shot=self._job(job_id)
        row=self.previews._latest(job,'preview-still-packet')
        require(row is not None,'No typed MCP still Preview packet.')
        self.flow._artifact(row['id'],job);value=decode_json(self.ws.read_bytes(row['path']))
        fields(value,('schema_version','contract','job_id','scene','frame','image','scope'))
        current_scope=decode_json(encode_json(self.flow._scope_signature(model,'preview',job['scope_id'])))
        require(value['contract']==STILL_CONTRACT and value['job_id']==job_id and
                value['scene']==spec['inputs']['scene'] and
                value['scope']==current_scope,
                'Still Preview packet is stale/mismatched.')
        self.flow._artifact(value['image']['artifact_id'],job)
        verify(self.ws,{key:value['image'][key] for key in ('path','sha256','bytes')})
        return {'packet_artifact':row['id'],'packet':value,
                'binding':digest(encode_json({'packet':binding(self.ws,row['path']),
                                              'image':binding(self.ws,value['image']['path']),
                                              'scope':value['scope']}))}

    def review(self,job_id,*,actor,decision,reason,confirmed_binding):
        text(actor);text(reason);require(decision in ('approved','rejected'),'Invalid still Preview decision.')
        with self.ws._writer():
            packet=self.packet(job_id);job=self.flow.job(job_id)
            require(job['status']=='waiting_input' and confirmed_binding==packet['binding'],
                    'Still Preview confirmation stale or worker active.')
            prefix=packet['packet']['image']['path'].rsplit('/',1)[0]
            receipt={'schema_version':1,'contract':STILL_CONTRACT,'job_id':job_id,
                     'packet_artifact':packet['packet_artifact'],'binding':confirmed_binding,
                     'actor':actor,'decision':decision,'reason':reason}
            review=self.previews._json(job,prefix+'/still-review-'+uuid4().hex+'.json',receipt,
                                       'preview-still-review','preview-still-review')
        return {'job_id':job_id,'review_artifact':review['artifact_id'],'decision':decision}

    def approved(self,job_id):
        job,_,_,_,_=self._job(job_id);packet=self.packet(job_id)
        row=self.previews._latest(job,'preview-still-review')
        require(row is not None,'Still Preview has no human confirmation.')
        self.flow._artifact(row['id'],job);receipt=decode_json(self.ws.read_bytes(row['path']))
        require(receipt['contract']==STILL_CONTRACT and receipt['job_id']==job_id and
                receipt['decision']=='approved' and receipt['binding']==packet['binding'] and
                receipt['packet_artifact']==packet['packet_artifact'],
                'Still Preview confirmation rejected/stale.')
        return {'review':binding(self.ws,row['path']),'receipt':receipt,'packet':packet}
