"""Phase 4 synthetic fixtures only; no actual Blender/FFmpeg certificate."""
from copy import deepcopy
from dataclasses import replace
import math
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4
import zlib

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import test_repository as repository_fixtures
import test_intake as intake_fixtures
from stock_video_studio.backup import BackupService
from stock_video_studio.blender import binding, reserve
from stock_video_studio.configuration import ContractError, digest, encode_json, decode_json
from stock_video_studio.preview_metrics import PreviewProfiles, METRIC, measure
from stock_video_studio.preview_media import media_properties, FFmpegInspector
from stock_video_studio.previews import Previews, HUMAN_FLAGS, STATE_KEYS
from stock_video_studio.repository import Repository
from stock_video_studio.workflow import Workflow
from stock_video_studio.workspace import Workspace


def png(rgb,width=320,height=180):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes(rgb)*width)*height))+chunk(b'IEND',b'')


def colors():return [(round(100+20*math.cos(i*math.tau/8)),round(100+20*math.sin(i*math.tau/8)),100) for i in range(8)]

def conditions():
    return {'blender_build':'SYNTHETIC-CONDITIONS-NOT-A-RENDER','engine':'eevee','view_transform':'AgX','look':'None',
            'exposure':0,'motion_blur':False,'warmup_frames':0,'width':320,'height':180,'fps_num':30,'fps_den':1,'codec':'h264','pix_fmt':'yuv420p'}

def profile_value():
    return {'schema_version':1,'id':'synthetic-loop','version':'v001','metric':METRIC,'scope':'fixtures','conditions':conditions(),
            'thresholds':{'endpoint_mae':.001,'wrap_ratio':2.5,'duplicate_epsilon':.00001,'motion_floor':.0001,'brightness_step':.1,'direction_cosine':.2}}


def make_frames(ws,name,values=None,endpoint=None):
    values=values or colors();prefix='assets/preview-fixtures/'+name+'-'+uuid4().hex
    frames=[]
    for i,color in enumerate(values):
        path=prefix+f'/{i+1:06d}.png';ws.create_bytes(path,png(color));frames.append(path)
    diagnostic=prefix+'/diagnostic.png';ws.create_bytes(diagnostic,png(endpoint if endpoint is not None else values[0]))
    return frames,diagnostic


def cases(ws):
    result=[]
    for kind in ('good','endpoint-jump','duplicate-pause','flicker'):
        values=colors();endpoint=None
        if kind=='endpoint-jump':endpoint=(0,0,0)
        if kind=='duplicate-pause':values[-1]=values[0]
        if kind=='flicker':values[3]=(255,255,255)
        frames,diagnostic=make_frames(ws,kind,values,endpoint)
        result.append({'kind':kind,'frames':frames,'endpoint':diagnostic,'conditions':conditions(),'evidence':'Synthetic labelled negative controls; not production calibration.'})
    return result


class MetricsTests(unittest.TestCase):
    def setUp(self):
        base=repository_fixtures.RepositoryTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        self.ws=base.ws;self.root=base.root
    def test_good_endpoint_and_wrap_are_different_checks(self):
        frames,endpoint=make_frames(self.ws,'good');result=measure(self.ws,frames,endpoint,'loop',profile_value()['thresholds'])
        self.assertEqual(result['technical'],'pass');self.assertEqual(result['loop'],'metric_pass');self.assertEqual(result['flags'],[])
        self.assertGreater(result['wrap_mae'],0);self.assertEqual(result['endpoint_mae'],0);self.assertEqual(result['visual'],'review_required')
    def test_broken_endpoint_and_duplicate_pause_detected(self):
        frames,endpoint=make_frames(self.ws,'endpoint',endpoint=(0,0,0))
        self.assertEqual(measure(self.ws,frames,endpoint,'loop',profile_value()['thresholds'])['technical'],'fail')
        values=colors();values[-1]=values[0];frames,endpoint=make_frames(self.ws,'pause',values)
        self.assertIn('possible_duplicate_endpoint_pause',measure(self.ws,frames,endpoint,'loop',profile_value()['thresholds'])['flags'])
    def test_flicker_direction_and_wrap_jump_flag_interpretation(self):
        values=colors();values[3]=(255,255,255);frames,endpoint=make_frames(self.ws,'flicker',values)
        self.assertIn('brightness_change',measure(self.ws,frames,endpoint,'loop',profile_value()['thresholds'])['flags'])
        values=colors();values[-2],values[-1]=values[-1],values[-2];frames,endpoint=make_frames(self.ws,'reverse',values)
        self.assertIn('possible_direction_change',measure(self.ws,frames,endpoint,'loop',profile_value()['thresholds'])['flags'])
        frames,endpoint=make_frames(self.ws,'jump',[(100+i,100,100) for i in range(8)])
        self.assertIn('wrap_jump',measure(self.ws,frames,endpoint,'loop',profile_value()['thresholds'])['flags'])
    def test_start_end_omits_loop_and_diagnostic_cannot_be_delivered(self):
        frames,endpoint=make_frames(self.ws,'start-end')
        self.assertEqual(measure(self.ws,frames,None,'start-end',profile_value()['thresholds'])['loop'],'not_applicable')
        with self.assertRaises(ContractError):measure(self.ws,frames,frames[0],'loop',profile_value()['thresholds'])
        with self.assertRaises(ContractError):measure(self.ws,[frames[0]]*8,endpoint,'loop',profile_value()['thresholds'])
    def test_calibration_requires_negative_controls_and_bound_human_approval(self):
        service=PreviewProfiles(self.ws);data=cases(self.ws)
        with self.assertRaises(ContractError):service.propose(profile_value(),data[:1])
        proposal=service.propose(profile_value(),data)
        with self.assertRaises(ContractError):service.load(proposal)
        with self.assertRaises(ContractError):service.approve(proposal,actor='human',reason='test',confirmed_binding='0'*64)
        approved=service.approve(proposal,actor='synthetic human',reason='synthetic fixtures only',confirmed_binding=service.binding(proposal))
        self.assertEqual(service.load(approved)['scope'],'fixtures')
        with self.assertRaises(ContractError):service.approve(proposal,actor='human',reason='reuse version forbidden',confirmed_binding=service.binding(proposal))
        original=Path(self.root/data[0]['frames'][0]);original.write_bytes(b'original updated after snapshot')
        self.assertEqual(service.load(approved)['scope'],'fixtures')
    def test_corrupt_frozen_calibration_and_nan_thresholds_block(self):
        service=PreviewProfiles(self.ws);proposal=service.propose(profile_value(),cases(self.ws))
        record=decode_json(self.ws.read_bytes(proposal));(self.root/record['cases'][0]['frames'][0]).write_bytes(b'corrupt')
        with self.assertRaises(ContractError):service.binding(proposal)
        value=profile_value();value['thresholds']['endpoint_mae']=float('nan')
        with self.assertRaises(ContractError):service.propose(value,[])
    def test_media_timing_duplicate_frames_audio_and_unknown_scan_block(self):
        expected={**conditions(),'frames':8};report=video_probe(expected)
        self.assertTrue(media_properties(report,expected)['timing_validated'])
        bad=deepcopy(report);bad['streams'][0]['nb_read_frames']='9'
        with self.assertRaises(ContractError):media_properties(bad,expected)
        bad=deepcopy(report);bad['frames'][3]['best_effort_timestamp_time']=bad['frames'][2]['best_effort_timestamp_time']
        with self.assertRaises(ContractError):media_properties(bad,expected)
        for field,value in (('field_order','unknown'),('avg_frame_rate','25/1'),('width',640)):
            bad=deepcopy(report);bad['streams'][0][field]=value
            with self.assertRaises(ContractError):media_properties(bad,expected)
        bad=deepcopy(report);bad['streams'].append({'codec_type':'audio'})
        with self.assertRaises(ContractError):media_properties(bad,expected)
    def test_missing_media_tools_do_not_install(self):
        with self.assertRaises(ContractError):FFmpegInspector(self.ws,ffmpeg='missing-ffmpeg-test',ffprobe='missing-ffprobe-test')


def video_probe(expected):
    return {'streams':[{'codec_type':'video','codec_name':'h264','pix_fmt':'yuv420p','width':320,'height':180,
              'sample_aspect_ratio':'1:1','field_order':'progressive','avg_frame_rate':'30/1','r_frame_rate':'30/1',
              'nb_read_frames':str(expected['frames']),'duration':str(expected['frames']/30)}],
            'format':{'format_name':'mov,mp4,m4a,3gp,3g2,mj2','duration':str(expected['frames']/30)},
            'frames':[{'best_effort_timestamp_time':f'{i/30:.6f}'} for i in range(expected['frames'])]}


class FixtureMedia:
    is_fixture=True
    def __init__(self,ws):self.ws=ws;self.mode='good';self.callback=None
    def inspect(self,video,prefix,expected,*,tick=None):
        reserve(self.ws,prefix)
        if self.callback:self.callback()
        if tick:tick()
        values=colors()
        if self.mode=='pause':values[-1]=values[0]
        frames=[]
        for i,color in enumerate(values,1):
            path=prefix+f'/frame-{i:06d}.png';self.ws._create(path,png(color));frames.append(path)
        return {'frames':frames,'properties':{**media_properties(video_probe(expected),expected),'full_decode':True},
                'tools':{'backend':'SYNTHETIC-ONLY; NO REAL FFmpeg'},'source':binding(self.ws,video)}


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=repository_fixtures.RepositoryTests(methodName='runTest');base.setUp();cls.addClassCleanup(base.doCleanups)
        service=PreviewProfiles(base.ws);proposal=service.propose(profile_value(),cases(base.ws))
        cls.profile=service.approve(proposal,actor='synthetic human',reason='test scope only',confirmed_binding=service.binding(proposal))
        prefix='runtime/intake'
        cls.profile_files={p.relative_to(base.root).as_posix():p.read_bytes() for p in (base.root/prefix).rglob('*') if p.is_file()}
    def setUp(self,clip_kind='loop'):
        self.base=intake_fixtures.IntakeTests(methodName='runTest');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.repo=self.base.repo;self.ws=self.base.ws;self.root=self.base.root
        for path,raw in self.profile_files.items():self.ws.create_bytes(path,raw)
        self.ws.create_bytes('config/defaults.json',(ROOT/'config/defaults.json').read_bytes())
        concept_value=intake_fixtures.proposal();concept_value['clip_kind']='start-end' if clip_kind=='start_end' else 'loop'
        concept=self.base.propose(concept_value)
        _,_,candidate,_=self.base.candidate(concept);self.base.approve(candidate);bindings=self.base.intake.production_bindings(self.base.request)
        old=self.base.base.model;p=replace(old.presentations[0],render_width=320,render_height=180)
        shot=replace(old.shots[0],frame_count=8,clip_kind=clip_kind)
        self.model=replace(old,presentations=(p,),shots=(shot,),outputs=(replace(old.outputs[0],width=320,height=180),))
        plan='runtime/intake/'+self.base.request+'/fixture-plan.txt';self.ws.create_text(plan,'Synthetic combined plan')
        ref=self.repo.record_approval(self.base.request,gate='reference',actor='synthetic human',bindings=bindings)
        full={**bindings,'plan':{'path':plan,'sha256':digest(b'Synthetic combined plan')}}
        approved=self.repo.record_approval(self.base.request,gate='plan',actor='synthetic human',bindings=full)
        self.repo.register_project(self.model,request_id=self.base.request,reference_approval=ref,plan_approval=approved)
        self.flow=Workflow(self.repo)
        self.scene=self.flow.enqueue(self.model.project.id,stage='scene',scope_id=self.model.revision.id,inputs=full,versions={'fixture':'not actual Blender'})
        for gate in ('reference','plan'):
            self.flow.decide(self.scene,gate=gate,actor='synthetic human',decision='approved',reason='fixture',confirmed_binding=self.flow.review_binding(self.scene,gate))
        claim=self.flow.claim('fixture',process_identity='synthetic-scene-only',job_id=self.scene)
        scene=self.artifact(claim,'scene','scene',b'SYNTHETIC scene fixture; not Blender')
        report=self.artifact(claim,'report','validation-report',b'{}')
        self.flow.record_checks(self.scene,claim['claim_token'],technical_pass=True,visual='pass',report_artifact=report,outputs={'scene':scene})
        self.flow.finish(self.scene,claim['claim_token'])
        self.inspector=FixtureMedia(self.ws);self.previews=Previews(self.repo,self.inspector)
        self.job=self.previews.request(self.model.project.id,p.id,self.scene,self.profile)
    def artifact(self,job,role,kind,data):
        intent=self.repo.begin_artifact(job['project_id'],revision_id=job['effective_revision'],kind=kind,
            relative=self.model.project.relative_dir+'/fixture/'+uuid4().hex+'.txt',expected_sha256=digest(data),expected_bytes=len(data),
            stage_key=job['input_key'],scope_kind=job['scope_kind'],scope_id=job['scope_id'],role=role)
        self.repo.write_artifact(intent,data);return intent
    def manifest(self,endpoint_color=None):
        prefix='assets/preview-input/'+uuid4().hex
        self.ws.create_bytes(prefix+'/source.mp4',b'SYNTHETIC MEDIA PROTOCOL; NOT AN MP4')
        self.ws.create_bytes(prefix+'/still.png',png(colors()[0]));self.ws.create_bytes(prefix+'/endpoint.png',png(endpoint_color or colors()[0]))
        spec=decode_json(self.flow.job(self.job)['specification'])
        return {'video':prefix+'/source.mp4','still':prefix+'/still.png','endpoint':prefix+'/endpoint.png' if self.model.shots[0].clip_kind=='loop' else None,
                'scene_sha256':spec['inputs']['scene']['sha256'],'conditions':conditions(),
                'state_checks':{key:'equal' for key in STATE_KEYS},'producer':'SYNTHETIC fixture, not actual Blender',
                'evidence':'Synthetic state assertions for guard tests only.'}
    def publish(self,manifest=None):return self.previews.publish(self.job,manifest or self.manifest())
    def review(self,decision='approved',**overrides):
        packet=self.previews.packet(self.job);checklist={**{key:True for key in HUMAN_FLAGS},'repeat_cycles':3}
        values={'actor':'synthetic human','decision':decision,'reason':'Synthetic review only',
                'confirmed_binding':packet['binding'],'checklist':checklist,'exceptions':[]};values.update(overrides)
        return self.previews.review(self.job,**values)
    def test_no_media_handoff_survives_reopen_without_claim_or_success(self):
        with Repository(self.ws,read_only=True) as repo:self.assertFalse(Previews(repo).status(self.job)['approved'])
        with self.assertRaises(ContractError):self.previews.packet(self.job)
        self.assertEqual(self.flow.job(self.job)['status'],'queued')
    def test_publish_waits_for_human_and_approval_finishes_preview_only(self):
        result=self.publish();self.assertFalse(result['approved']);self.assertEqual(result['state'],'waiting_input')
        with self.assertRaises(ContractError):self.previews.approved(self.job)
        self.review();self.assertEqual(self.flow.job(self.job)['status'],'succeeded')
        self.assertTrue(self.previews.status(self.job)['approved']);self.assertFalse(self.previews.status(self.job)['production_preview_verified'])
        self.assertEqual(self.repo.db.execute("SELECT COUNT(*) FROM workflow_jobs WHERE stage IN ('sample','render')").fetchone()[0],0)
    def test_wrong_scene_conditions_and_fixture_production_scope_block(self):
        manifest=self.manifest();manifest['scene_sha256']='0'*64
        with self.assertRaises(ContractError):self.publish(manifest)
        manifest=self.manifest();manifest['conditions']['warmup_frames']=4
        with self.assertRaises(ContractError):self.publish(manifest)
        self.inspector.is_fixture=False
        with self.assertRaises(ContractError):self.publish()
        self.assertEqual(self.flow.job(self.job)['status'],'queued')
    def test_technical_endpoint_failure_cannot_be_waived(self):
        result=self.publish(self.manifest((0,0,0)));self.assertEqual(result['technical'],'fail')
        with self.assertRaises(ContractError):self.review(exceptions=[{'flag':'periodic_endpoint_mismatch','reason':'cannot waive facts'}])
        self.review('rejected');self.assertFalse(self.previews.status(self.job)['approved'])
    def test_declared_nonperiodic_light_is_technical_failure(self):
        manifest=self.manifest();manifest['state_checks']['lights']='different';self.publish(manifest)
        with self.assertRaises(ContractError):self.review()
    def test_pause_and_unmeasured_state_need_scoped_reasons(self):
        self.inspector.mode='pause';manifest=self.manifest();manifest['state_checks']['temporal_history']='unmeasured';self.publish(manifest)
        packet=self.previews.packet(self.job);flags=packet['validation']['metrics']['flags']
        with self.assertRaises(ContractError):self.review()
        self.review(exceptions=[{'flag':flag,'reason':'Synthetic intended hold/manual whole-clip inspection for this packet only'} for flag in flags])
        self.assertTrue(self.previews.status(self.job)['approved'])
    def test_no_whole_clip_or_three_repeats_prevents_approval(self):
        self.publish();checklist={**{key:True for key in HUMAN_FLAGS},'repeat_cycles':2}
        with self.assertRaises(ContractError):self.review(checklist=checklist)
        checklist['repeat_cycles']=3;checklist['whole_clip']=False
        with self.assertRaises(ContractError):self.review(checklist=checklist)
    def test_changed_video_and_stale_binding_invalidate_confirmation(self):
        self.publish();packet=self.previews.packet(self.job)
        with self.assertRaises(ContractError):self.review(confirmed_binding='0'*64)
        self.review();(self.root/packet['bundle']['video']['path']).write_bytes(b'fixture corruption')
        with self.assertRaises(ContractError):self.previews.approved(self.job)
        with self.assertRaises(ContractError):self.flow._result_valid(self.flow.job(self.job))
    def test_rejection_after_success_blocks_existing_preview_dependency(self):
        self.publish();self.review();self.review('rejected')
        with self.assertRaises(ContractError):self.flow._result_valid(self.flow.job(self.job))
        self.assertFalse(self.previews.status(self.job)['approved'])
    def test_preview_generation_failure_and_cancel_preserve_attempts(self):
        with patch.object(self.inspector,'inspect',side_effect=OSError('synthetic decoder failure')):
            with self.assertRaises(OSError):self.publish()
        self.assertEqual(self.flow.job(self.job)['status'],'failed')
        self.assertTrue(list((self.root/'runtime/jobs').glob('preview-*')))
        self.flow.resume(self.job,actor='human')
        self.inspector.callback=lambda:self.flow.cancel(self.job,actor='human',reason='stop')
        self.assertEqual(self.publish()['state'],'cancelled')
    def test_interrupted_review_completion_recovers_existing_human_record(self):
        self.publish()
        with patch.object(self.previews,'complete',side_effect=RuntimeError('stop after review persisted')):
            with self.assertRaises(RuntimeError):self.review()
        self.assertTrue(self.previews.approved(self.job));self.previews.complete(self.job)
        self.assertEqual(self.flow.job(self.job)['status'],'succeeded')
    def test_validator_cannot_finish_preview_without_human_review(self):
        self.publish();packet=self.previews.packet(self.job);self.flow.resume(self.job,actor='fixture worker')
        claim=self.flow.claim('fixture',process_identity='fixture',job_id=self.job)
        self.flow.record_checks(self.job,claim['claim_token'],technical_pass=True,visual='pass',
                                report_artifact=packet['bundle']['report']['artifact_id'],outputs={'preview':packet['bundle_artifact']})
        with self.assertRaises(ContractError):self.flow.finish(self.job,claim['claim_token'])
        self.flow.fail(self.job,claim['claim_token'],reason='fixture stopped')
    def test_metadata_preserves_review_camera_change_invalidates_it(self):
        self.publish();self.review();before=self.previews.approved(self.job)['packet']['binding']
        old=self.repo.snapshot(self.model.project.id)
        revision=replace(old.revision,id=str(uuid4()),number=2,parent_id=old.revision.id,metadata_sha256=digest(b'new metadata'))
        after=replace(old,revision=revision,shots=tuple(replace(s,revision_id=revision.id) for s in old.shots))
        self.flow.apply_revision(after)
        self.assertEqual(self.previews.approved(self.job)['packet']['binding'],before)
        revision2=replace(revision,id=str(uuid4()),number=3,parent_id=revision.id)
        camera=replace(after.presentations[0],camera_sha256=digest(b'new camera'))
        changed=replace(after,revision=revision2,shots=tuple(replace(s,revision_id=revision2.id) for s in after.shots),presentations=(camera,))
        self.flow.apply_revision(changed)
        with self.assertRaises(ContractError):self.previews.approved(self.job)
    def test_new_preview_round_needs_fresh_media_and_review(self):
        self.publish();self.review()
        other=self.previews.request(self.model.project.id,self.model.presentations[0].id,self.scene,self.profile,round_version='v002')
        self.assertNotEqual(other,self.job)
        with self.assertRaises(ContractError):self.previews.approved(other)
    def test_render_preview_binding_tracks_review_and_budget_stays_separate(self):
        self.publish();self.review();packet=self.previews.packet(self.job)
        scene=decode_json(self.flow.job(self.job)['specification'])['inputs']['scene']
        preview={'path':packet['bundle']['report']['path'].rsplit('/',1)[0]+'/preview.json',
                 'sha256':self.repo._intent(packet['bundle_artifact'])['expected_sha256']}
        sample=self.flow.enqueue(self.model.project.id,stage='sample',scope_id=self.model.presentations[0].id,
            inputs={'scene':scene,'preview':preview},dependencies=[self.job],versions={'fixture':'NO ACTUAL TIMING OR RENDER'})
        claim=self.flow.claim('fixture',process_identity='fixture-sample',job_id=sample)
        estimate=self.artifact(claim,'estimate','estimate',b'SYNTHETIC estimate; not actual time/budget')
        report=self.artifact(claim,'report','validation-report',b'{}')
        self.flow.record_checks(sample,claim['claim_token'],technical_pass=True,visual='pass',report_artifact=report,outputs={'estimate':estimate})
        self.flow.finish(sample,claim['claim_token']);estimate_row=self.repo._intent(estimate)
        render=self.flow.enqueue(self.model.project.id,stage='render',scope_id=self.model.presentations[0].id,
            inputs={'scene':scene,'preview':preview,'estimate':{'path':estimate_row['path'],'sha256':estimate_row['expected_sha256']}},
            dependencies=[self.job,sample],versions={'fixture':'NO RENDER EXECUTOR'})
        bound=self.flow.review_binding(render,'preview')
        self.flow.decide(render,gate='preview',actor='synthetic human',decision='approved',reason='fixture preview only',confirmed_binding=bound)
        self.assertIsNone(self.flow.claim('fixture',process_identity='not-run',job_id=render))
        self.review('rejected')
        with self.assertRaises(ContractError):self.flow.review_binding(render,'preview')
        self.review();self.assertNotEqual(self.flow.review_binding(render,'preview'),bound)
        self.assertFalse(self.flow._approved(self.flow.job(render),'preview'))
        self.assertIsNone(self.flow.claim('fixture',process_identity='not-run',job_id=render))
    def test_input_snapshot_survives_later_producer_edits(self):
        manifest=self.manifest();still=binding(self.ws,manifest['still']);endpoint=binding(self.ws,manifest['endpoint'])
        def edit_originals():
            (self.root/manifest['still']).write_bytes(png((0,0,0),640,360))
            (self.root/manifest['endpoint']).write_bytes(png((0,0,0)))
        self.inspector.callback=edit_originals
        self.publish(manifest);packet=self.previews.packet(self.job)
        self.assertEqual(packet['bundle']['still']['sha256'],still['sha256'])
        self.assertEqual(packet['bundle']['endpoint']['sha256'],endpoint['sha256'])
        self.review();self.assertTrue(self.previews.status(self.job)['approved'])
    def test_backup_restore_preserves_pending_and_approved_preview(self):
        self.publish();service=BackupService(self.ws);backup=service.create(quiesced=True)
        target=service.restore(backup,destination='runtime/restores/pending-preview')
        with Repository(Workspace(self.root/target),read_only=True) as repo:
            self.assertFalse(Previews(repo).status(self.job)['approved']);self.assertTrue(Previews(repo).packet(self.job))
        self.review();backup=service.create(quiesced=True);target=service.restore(backup,destination='runtime/restores/approved-preview')
        with Repository(Workspace(self.root/target),read_only=True) as repo:self.assertTrue(Previews(repo).approved(self.job))


class ActualMediaTest(unittest.TestCase):
    def test_actual_ffmpeg_full_decode_pending(self):
        import os,shutil,subprocess
        if os.environ.get('SVS_TEST_FFMPEG')!='1':self.skipTest('Actual FFmpeg integration is opt-in; tools not installed by this task.')
        self.assertTrue(shutil.which('ffmpeg') and shutil.which('ffprobe'))
        base=repository_fixtures.RepositoryTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        frames,_=make_frames(base.ws,'actual-media');directory=base.root/frames[0];directory=directory.parent
        video='runtime/actual-media-'+uuid4().hex+'.mp4'
        result=subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-framerate','30','-i',str(directory/'%06d.png'),
            '-frames:v','8','-c:v','libx264','-pix_fmt','yuv420p',str(base.root/video)],capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0)
        with base.ws._writer():
            receipt=FFmpegInspector(base.ws).inspect(video,'runtime/jobs/actual-media-'+uuid4().hex,{**conditions(),'frames':8})
        self.assertTrue(receipt['properties']['full_decode']);self.assertEqual(len(receipt['frames']),8)


class StartEndPreviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        PreviewTests.setUpClass();cls.addClassCleanup(PreviewTests.doClassCleanups)
    def test_reveal_clip_approval_does_not_require_a_loop_seam(self):
        base=PreviewTests(methodName='runTest');base.setUp(clip_kind='start_end');self.addCleanup(base.doCleanups)
        base.publish();checklist={**{key:True for key in HUMAN_FLAGS},'seam_slow':False,'repeat_cycles':0}
        base.review(checklist=checklist)
        self.assertTrue(base.previews.status(base.job)['approved'])
        self.assertEqual(base.previews.packet(base.job)['validation']['metrics']['loop'],'not_applicable')
