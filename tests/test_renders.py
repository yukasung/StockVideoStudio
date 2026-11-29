"""Synthetic Phase 5 protocols; these are not render/stock acceptance."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import test_previews as fixtures
from stock_video_studio.blender import binding, Cancelled
from stock_video_studio.configuration import ContractError, decode_json, encode_json
from stock_video_studio.delivery import DeliveryProfiles, delivery_properties
from stock_video_studio.renders import Renders, REVIEW_FLAGS


def profile():
    return {'schema_version':1,'id':'synthetic-delivery','version':'v001','scope':'fixtures','native':[320,180],'hd':[160,90],
            'crf':18,'preset':'medium','source_transfer':'iec61966-2-1','color_primaries':'bt709','color_transfer':'bt709',
            'color_matrix':'bt709','color_range':'tv','frame_timeout':30}


class Backend:
    is_fixture=True
    def __init__(self,ws):self.ws=ws;self.frames=[];self.fail_index=None;self.callback=None;self.bad_color=False;self.fail_encode=False
    def identity(self,kind='render'):return {'synthetic':'NOT REAL Blender OR FFmpeg'}
    def render_frame(self,source,root,output,index,settings,profile,*,tick):
        tick()
        if self.callback:self.callback()
        tick()
        if self.fail_index==index:
            self.ws._create(output,b'partial retained');raise OSError('Synthetic crash')
        self.frames.append(index);self.ws._create(output,fixtures.png(fixtures.colors()[index-1]))
    def encode(self,frames,root,output,fps,profile,*,tick):
        tick();self.ws._create(output,b'SYNTHETIC NATIVE; NOT MP4')
        if self.fail_encode:raise OSError('Synthetic encode crash')
    def convert(self,source,root,output,size,profile,*,tick):tick();self.ws._create(output,b'SYNTHETIC HD; NOT MP4')
    def inspect(self,path,root,expected,profile,*,tick):
        tick();color={k:profile[k] for k in ('color_primaries','color_transfer','color_matrix','color_range')}
        if self.bad_color:color['color_range']='pc'
        return {**expected,'full_decode':True,'color':color,'mode':'fixtures'}


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.PreviewTests.setUpClass();cls.addClassCleanup(fixtures.PreviewTests.doClassCleanups)
    def setUp(self):
        self.base=fixtures.PreviewTests(methodName='runTest');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.base.publish();self.base.review();self.repo=self.base.repo;self.ws=self.base.ws;self.flow=self.base.flow
        self.backend=Backend(self.ws);self.service=Renders(self.repo,self.backend)
        self.profile=DeliveryProfiles(self.ws).create(profile())
        self.service.select_profile(self.base.model.project.id,self.base.model.presentations[0].id,self.profile)
        self.sample=self.service.sample_request(self.base.job,self.profile)
    def render(self,seconds=600,bytes_limit=32*1024*1024):
        self.service.run(self.sample);self.backend.frames=[]
        job=self.service.render_request(self.sample,seconds=seconds,bytes_limit=bytes_limit)
        return job
    def authorize(self,job):
        return self.service.authorize(job,actor='synthetic human',reason='Fixtures only',confirmed_binding=self.service.authorization(job)['binding'])
    def approve(self,job,decision='approved',**kwargs):
        return self.service.review(job,actor='synthetic human',decision=decision,reason='Fixtures only',
            confirmed_binding=self.service.packet(job)['binding'],checklist={**{key:True for key in REVIEW_FLAGS},'repeat_cycles':3},**kwargs)
    def test_full_flow_waits_for_review_and_preserves_native(self):
        job=self.render();self.authorize(job);result=self.service.run(job)
        self.assertEqual(result['state'],'waiting_input');self.assertEqual(self.backend.frames,list(range(1,9)))
        self.assertEqual(self.service.inventory(job)['missing'],[])
        with self.assertRaises(ContractError):self.service.convert_request(job)
        self.approve(job);self.assertEqual(self.flow.job(job)['status'],'succeeded')
        source=binding(self.ws,result['video']['path']);convert=self.service.convert_request(job)
        hd=self.service.run(convert);self.assertEqual(hd['state'],'waiting_input');self.assertEqual(binding(self.ws,source['path']),source)
        self.approve(convert);self.assertEqual(self.flow.job(convert)['status'],'succeeded')
        self.assertEqual(Path(source['path']).parent,Path(hd['video']['path']).parent)
        self.assertTrue(self.repo.integrity_check())
    def test_no_budget_or_too_small_budget_never_claims(self):
        job=self.render(seconds=1,bytes_limit=100)
        with self.assertRaises(ContractError):self.authorize(job)
        with self.assertRaises(ContractError):self.service.run(job)
        self.assertEqual(self.flow.job(job)['attempt'],0)
    def test_interrupted_and_corrupt_frame_resume_uses_new_paths(self):
        job=self.render();self.authorize(job);self.backend.fail_index=4
        with self.assertRaises(OSError):self.service.run(job)
        inventory=self.service.inventory(job);old=inventory['frames'][2]['path']
        self.ws.path(old).write_bytes(b'corrupt');self.assertEqual(self.service.inventory(job)['missing'],[2,4,5,6,7,8])
        self.backend.fail_index=None;self.backend.frames=[];self.flow.resume(job,actor='synthetic human');self.service.run(job)
        self.assertEqual(self.backend.frames,[2,4,5,6,7,8]);self.assertEqual(self.ws.read_bytes(old),b'corrupt')
        self.assertNotEqual(self.service.inventory(job)['frames'][2]['path'],old)
    def test_encode_failure_reuses_all_frames_and_encodes_fresh(self):
        job=self.render();self.authorize(job);self.backend.fail_encode=True
        with self.assertRaises(OSError):self.service.run(job)
        self.backend.fail_encode=False;self.backend.frames=[];self.flow.resume(job,actor='synthetic human');self.service.run(job)
        self.assertEqual(self.backend.frames,[])
        self.assertGreaterEqual(len(list((self.ws.root/'runtime/jobs').rglob('native.mp4'))),2)
    def test_reconcile_registered_intent_after_inventory_commit_gap(self):
        job=self.render();self.authorize(job)
        real=self.service._record_frame
        def crash(*args):raise OSError('after publication before inventory')
        with patch.object(self.service,'_record_frame',side_effect=crash):
            with self.assertRaises(OSError):self.service.run(job)
        self.backend.frames=[];self.flow.resume(job,actor='synthetic human');self.service.run(job)
        self.assertEqual(self.backend.frames,list(range(2,9)))
    def test_reconcile_written_file_before_artifact_database_commit(self):
        job=self.render();self.authorize(job);real=self.repo.finalize_artifact;stopped=[False]
        def crash(intent):
            if self.repo._intent(intent)['kind']=='render-frame' and not stopped[0]:stopped[0]=True;raise OSError('before finalization')
            return real(intent)
        with patch.object(self.repo,'finalize_artifact',side_effect=crash):
            with self.assertRaises(OSError):self.service.run(job)
        self.backend.frames=[];self.flow.resume(job,actor='synthetic human');self.service.run(job)
        self.assertEqual(self.backend.frames,list(range(2,9)))
    def test_cancel_and_insufficient_space_preserve_attempt(self):
        job=self.render();self.authorize(job)
        with patch('stock_video_studio.renders.shutil.disk_usage',return_value=type('Disk',(),{'free':0})()):
            with self.assertRaises(ContractError):self.service.run(job)
        self.flow.resume(job,actor='synthetic human')
        self.backend.callback=lambda:self.flow.cancel(job,actor='synthetic human',reason='fixture')
        self.assertEqual(self.service.run(job)['state'],'cancelled');self.assertEqual(self.flow.job(job)['status'],'cancelled')
    def test_color_failure_never_publishes_or_approves(self):
        job=self.render();self.authorize(job);self.backend.bad_color=True
        with self.assertRaises(ContractError):self.service.run(job)
        with self.assertRaises(ContractError):self.service.packet(job)
    def test_stale_rejected_or_corrupt_output_review_blocks_dependencies(self):
        job=self.render();self.authorize(job);result=self.service.run(job);self.approve(job)
        self.approve(job,decision='rejected')
        with self.assertRaises(ContractError):self.service.convert_request(job)
        self.approve(job);self.ws.path(result['video']['path']).write_bytes(b'corrupt')
        with self.assertRaises(ContractError):self.service.convert_request(job)
    def test_direct_finish_cannot_bypass_final_human_review(self):
        job=self.render();self.authorize(job);self.service.run(job);packet=self.service.packet(job)
        self.flow.resume(job,actor='synthetic human');claim=self.flow.claim('fixture',process_identity='synthetic',job_id=job)
        self.flow.record_checks(job,claim['claim_token'],technical_pass=True,visual='pass',report_artifact=packet['report_artifact'],outputs=packet['outputs'])
        with self.assertRaises(ContractError):self.flow.finish(job,claim['claim_token'])
        self.flow.fail(job,claim['claim_token'],reason='test end')
    def test_profile_is_immutable_and_mixing_fixture_production_blocks(self):
        with self.assertRaises(ContractError):DeliveryProfiles(self.ws).create(profile())
        value=profile();value['id']='bad';value['scope']='production'
        with self.assertRaises(ContractError):DeliveryProfiles(self.ws).create(value)
    def test_expired_lease_requires_dead_probe_and_resumes_matching_frames(self):
        job=self.render();self.authorize(job);self.backend.fail_index=4
        with patch.object(self.service.flow,'fail',return_value=None):
            with self.assertRaises(OSError):self.service.run(job)
        active=self.flow.job(job);self.assertEqual(active['status'],'running');self.assertTrue(self.ws.path(active['process_identity']).is_dir())
        self.service.flow.clock=lambda:active['lease_until']+1
        self.assertEqual(self.service.flow.recover_expired(job,probe=lambda identity:'unknown'),'running')
        self.assertEqual(self.service.flow.recover_expired(job,probe=lambda identity:'alive'),'running')
        self.assertEqual(self.service.flow.recover_expired(job,probe=lambda identity:'dead'),'interrupted')
        self.service.flow.resume(job,actor='synthetic human');self.backend.fail_index=None;self.backend.frames=[]
        self.service.run(job);self.assertEqual(self.backend.frames,[4,5,6,7,8])

    def test_output_collision_never_overwrites_and_unknown_frame_is_not_adopted(self):
        job=self.render();self.authorize(job);result=self.service.run(job)
        original=binding(self.ws,result['video']['path']);token=Path(original['path']).stem.rsplit('-',1)[1]
        self.flow.resume(job,actor='synthetic human')
        class Fixed:
            hex=token
        with patch('stock_video_studio.renders.uuid4',return_value=Fixed()):
            with self.assertRaises((ValueError,OSError)):self.service.run(job)
        self.assertEqual(binding(self.ws,original['path']),original)
        self.ws.create_bytes('runtime/jobs/unknown-valid-frame.png',fixtures.png((1,2,3)))
        self.assertNotIn('runtime/jobs/unknown-valid-frame.png',str(self.service.inventory(job)))

    def test_modified_scene_and_toolchain_reject_resume_before_claim(self):
        job=self.render();self.authorize(job)
        with patch.object(self.backend,'identity',return_value={'synthetic':'changed'}):
            with self.assertRaises(ContractError):self.service.run(job)
        scene=decode_json(self.flow.job(job)['specification'])['inputs']['scene']['path']
        self.ws.path(scene).write_bytes(b'changed Scene')
        with self.assertRaises(ContractError):self.service.run(job)
        self.assertEqual(self.flow.job(job)['attempt'],0)

    def test_media_tags_require_full_matching_contract(self):
        expected={**fixtures.conditions(),'frames':8};probe=fixtures.video_probe(expected)
        for key in ('color_primaries','color_transfer','color_space'):probe['streams'][0][key]='bt709'
        probe['streams'][0]['color_range']='tv';self.assertTrue(delivery_properties(probe,expected,profile())['timing_validated'])
        probe['streams'][0]['color_range']='pc'
        with self.assertRaises(ContractError):delivery_properties(probe,expected,profile())


class ExistingMediaIntegrationTests(unittest.TestCase):
    def test_optin_encode_decode_and_preserved_native_downscale(self):
        import os
        from stock_video_studio.delivery import DeliveryBackend
        import test_repository as repository_fixtures
        ffmpeg=os.environ.get('SVS_FFMPEG_TEST_EXECUTABLE');ffprobe=os.environ.get('SVS_FFPROBE_TEST_EXECUTABLE')
        if not ffmpeg or not ffprobe:self.skipTest('Set explicit existing FFmpeg/FFprobe paths; no automatic installation.')
        base=repository_fixtures.RepositoryTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        ws=base.ws;backend=DeliveryBackend(ws,ffmpeg=ffmpeg,ffprobe=ffprobe);value=profile()
        with ws._writer():
            root='runtime/jobs/delivery-real-'+uuid4().hex
            from stock_video_studio.blender import reserve
            reserve(ws,root);frames=[]
            for index,color in enumerate(fixtures.colors(),1):
                path=root+f'/input-{index}.png';ws._create(path,fixtures.png(color));frames.append(path)
            native=root+'/native.mp4';backend.encode(frames,root,native,'30/1',value,tick=lambda:None)
            expected={'width':320,'height':180,'frames':8,'fps_num':30,'fps_den':1,'codec':'h264','pix_fmt':'yuv420p'}
            self.assertTrue(backend.inspect(native,root,expected,value,tick=lambda:None)['full_decode'])
            original=binding(ws,native);hd=root+'/hd.mp4';backend.convert(native,root,hd,[160,90],value,tick=lambda:None)
            self.assertTrue(backend.inspect(hd,root,{**expected,'width':160,'height':90},value,tick=lambda:None)['full_decode'])
            self.assertEqual(binding(ws,native),original)

if __name__=='__main__':unittest.main()
