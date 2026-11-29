"""Phases 6–8 fixture-only acceptance; no actual production or network."""
from copy import deepcopy
from contextlib import redirect_stdout,redirect_stderr
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch,Mock
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import test_renders as render_fixtures
import test_intake as intake_fixtures
from stock_video_studio.blender import binding,verify
from stock_video_studio.configuration import ContractError,digest,encode_json,decode_json
from stock_video_studio.metadata import Metadata,FLAGS,PlatformProfiles,SOURCES,bangkok_today
from stock_video_studio.batches import Batches,ExpansionLibrary
from stock_video_studio.uploads import Uploads,UploadAccounts,CurlSFTP,ManualUploads
from stock_video_studio.repository import Repository
from stock_video_studio.workspace import Workspace
from stock_video_studio.renders import Renders
from stock_video_studio.workflow import Workflow
from stock_video_studio.previews import Previews
from stock_video_studio.cli import main


def value(rights):
    words=['cybersecurity','data protection','tunnel','digital','animation']
    return {'schema_version':1,'titles':{'visual':{'text':'Glowing digital tunnel','reason_th':'บรรยายภาพที่เห็น'},'conceptual':{'text':'Cybersecurity tunnel concept','reason_th':'สื่อแนวคิดตามภาพ'}},
        'title_choice':'visual','description':'A glowing digital tunnel moves forward.',
        'keywords':[{'id':'term-'+str(i),'text':word,'pool':'primary' if i<4 else 'supplementary','reason_th':'ตรงกับวิดีโอจำลอง','evidence':['final video inspection: synthetic fixture'],
                    'claim':'concept' if i<2 else 'visible','pack':None} for i,word in enumerate(words)],
        'selected':['term-'+str(i) for i in range(5)],'claims':[],
        'rights':{'resolved':True,'no_brands_people_ip':True,'evidence':[rights]},
        'ai_usage':[{'stage':'reference','tool':'synthetic fixture','usage':'reference-only','evidence':rights}],
        'inspection':{'whole_video':True,'stills':True,'technical':True,'gaps':[]},'user_edits':'Human fixture edits retained'}


class Adapter:
    is_fixture=True
    def __init__(self,outcome='completed'):self.outcome=outcome;self.calls=[]
    def upload(self,*args):
        self.calls.append(args)
        if self.outcome=='raise':raise OSError('FAKE-SENSITIVE-ERROR-DO-NOT-LOG')
        return {'transfer':self.outcome}


class CompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        render_fixtures.RenderTests.setUpClass();cls.addClassCleanup(render_fixtures.RenderTests.doClassCleanups)
        base=render_fixtures.RenderTests(methodName='runTest');base.setUp();cls.addClassCleanup(base.doCleanups)
        job=base.render();base.authorize(job);base.service.run(job);base.approve(job)
        hd=base.service.convert_request(job);base.service.run(hd);base.approve(hd)
        base.ws.create_text('assets/completion-fixture-rights.txt','Synthetic fixture provenance; NOT real asset rights.')
        cls.source=base;cls.render_id=job;cls.hd_id=hd
        cls.proofs={key:base.service.approved(key) for key in (job,hd)}
    def setUp(self):
        self.root=ROOT/'runtime/completion-tests'/uuid4().hex;self.root.mkdir(parents=True)
        for marker in ('README.md','AGENTS.md','.python-version'):(self.root/marker).write_bytes((self.source.ws.root/marker).read_bytes())
        self.ws=Workspace(self.root)
        for path in self.source.ws.root.rglob('*'):
            if path.is_file() and not path.name.endswith(('.sqlite3','-wal','-shm','.lock')):
                relative=path.relative_to(self.source.ws.root).as_posix()
                if relative not in ('README.md','AGENTS.md','.python-version'):self.ws.create_bytes(relative,path.read_bytes())
        target=sqlite3.connect(self.root/'runtime/studio.sqlite3');self.source.repo.db.backup(target);target.close()
        self.repo=Repository(self.ws);self.addCleanup(self.repo.close);self.service=Metadata(self.repo)
        self.rights=binding(self.ws,'assets/completion-fixture-rights.txt');self.data=value(self.rights)
        # Isolate new-stage tests at the already-tested Phase 5 boundary. The full
        # unpatched chain is tested separately; every copied proof/file remains bound.
        proofs=self.proofs;real_result=Workflow._result_valid
        def checked_delivery(service,job_id):
            packet,review=deepcopy(proofs[job_id]);job=service.flow.job(job_id)
            if job['status']!='succeeded':raise ContractError('Fixture prerequisite incomplete.')
            for member in (packet['video'],packet['report']):verify(service.ws,{k:member[k] for k in ('path','sha256','bytes')})
            if packet['validation']['original']:verify(service.ws,packet['validation']['original'])
            row=Previews(service.repo)._latest(job,'delivery-human-review');service.flow._artifact(row['id'],job)
            current=decode_json(service.ws.read_bytes(row['path']))
            if current['decision']!='approved' or current['binding']!=packet['binding']:raise ContractError('Fixture review stale.')
            return packet,review
        def checked_result(flow,job,**kwargs):
            if job['id'] not in proofs:return real_result(flow,job,**kwargs)
            checked_delivery(Renders(flow.repo),job['id']);flow._verify_inputs(job)
            result=flow.db.execute('SELECT outputs FROM workflow_results WHERE job_id=?',(job['id'],)).fetchone()
            outputs=decode_json(result[0]);flow._outputs(job,outputs);return outputs
        self.boundary_patches=[]
        for target,replacement in (('stock_video_studio.renders.Renders.approved',checked_delivery),('stock_video_studio.workflow.Workflow._result_valid',checked_result)):
            patcher=patch(target,replacement);patcher.start();self.addCleanup(patcher.stop);self.boundary_patches.append(patcher)

    def metadata(self,approve=True):
        job=self.service.request(self.render_id,self.hd_id,self.data);self.service.build(job)
        if approve:self.review(job)
        return job
    def review(self,job,decision='approved'):
        return self.service.review(job,actor='fixture human',decision=decision,reason='Synthetic only',confirmed_binding=self.service.packet(job)['binding'],checklist={k:True for k in FLAGS})
    def profile(self):
        today=bangkok_today();return PlatformProfiles(self.ws).create({'id':'adobe-stock','version':'v001','scope':'fixtures','checked_on':today.isoformat(),'expires_on':(today+timedelta(days=7)).isoformat(),
            'sources':SOURCES,'reviewer':'fixture policy reviewer','notes':'Synthetic profile, not production readiness'})
    def disclosure(self):return {'classification':'reference-only','created_using_generative_ai':False,'actor':'fixture human','reason':'Synthetic classification for guard tests only','evidence':[self.rights]}
    def upload(self,adapter=None):
        job=self.metadata();prepared=self.service.prepare(job,profile_path=self.profile(),disclosure=self.disclosure())
        accounts=UploadAccounts(self.ws);proposal=accounts.propose({'alias':'fixture-account','host':'sftp.example.invalid','port':22,'host_key_sha256':'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=','user_sha256':digest(b'fixture-user')})
        account=accounts.enable(proposal,actor='fixture human',reason='No real account',confirmed_binding=binding(self.ws,proposal)['sha256'])
        service=Uploads(self.repo,adapter or Adapter(),clock=lambda:1000);request=service.request(prepared['artifact_id'],variant='native',account_path=account)
        return service,request,job
    def authorize(self,service,request):return service.authorize(request,actor='fixture human',reason='Mock transfer only',confirmed_binding=service.packet(request)['binding'],expires_at=1500,exclusive_session=True)
    def test_unpatched_delivery_to_metadata_preparation_chain(self):
        for patcher in self.boundary_patches:patcher.stop()
        job=self.metadata();self.assertEqual(decode_json(self.ws.read_bytes(self.service.prepare(job)['path']))['status'],'generic_prepared')

    def test_metadata_draft_waits_and_selection_order_is_exact(self):
        self.data['selected']=['term-2','term-0','term-1'];job=self.metadata(False);packet=self.service.packet(job)
        self.assertEqual(packet['keywords'],['tunnel','cybersecurity','data protection']);self.assertEqual(len(packet['top10']),3)
        with self.assertRaises(ContractError):self.service.prepare(job)
        self.review(job);self.assertEqual(self.repo.db.execute('SELECT status FROM workflow_jobs WHERE id=?',(job,)).fetchone()[0],'succeeded')
        prepared=self.service.prepare(job);record=decode_json(self.ws.read_bytes(prepared['path']));self.assertEqual(record['status'],'generic_prepared');self.assertFalse(record['uploads'])
    def test_false_loop_unresolved_rights_and_duplicate_keywords_block(self):
        for mutation in ('duplicate','rights','gaps','technique'):
            data=deepcopy(self.data)
            if mutation=='duplicate':data['keywords'][1]['text']='CYBERSECURITY'
            if mutation=='rights':data['rights']['resolved']=False
            if mutation=='gaps':data['inspection']['gaps']=['whole clip not checked']
            if mutation=='technique':data['keywords'][0]['claim']='technique'
            with self.assertRaises(ContractError):self.service.request(self.render_id,self.hd_id,data)
    def test_overview_idempotent_and_external_edit_is_preserved(self):
        job=self.metadata();path=self.service.overview(job);raw=self.ws.read_bytes(path)
        self.assertEqual(self.service.overview(job),path)
        self.ws.path(path).write_bytes(b'operator edits')
        with self.assertRaises(ContractError):self.service.overview(job)
        self.assertEqual(self.ws.read_bytes(path),b'operator edits');self.assertIn(b'Keywords:',raw)
    def test_rejection_and_known_false_claim_block_export(self):
        job=self.metadata();self.review(job,'rejected')
        with self.assertRaises(ContractError):self.service.prepare(job)
        self.review(job);self.service.hold(job,actor='fixture human',reason='known false claim')
        with self.assertRaises(ContractError):self.service.overview(job)
    def test_variant_draft_preserves_edits_and_requires_new_review(self):
        job=self.metadata();self.data['description']='A digital tunnel glows in motion.'
        new=self.service.request(self.render_id,self.hd_id,self.data,source_job=job);packet=self.service.build(new)
        self.assertIn('description',packet['source_changes']['changed_fields']);self.assertEqual(packet['source_changes']['previous_user_edits'],'Human fixture edits retained')
        with self.assertRaises(ContractError):self.service.approved(new)
    def test_platform_current_rules_limits_and_disclosure(self):
        job=self.metadata();profile=self.profile();packet=self.service.packet(job)
        self.assertEqual(PlatformProfiles(self.ws).check(profile,packet,self.disclosure())['id'],'adobe-stock')
        packet['keywords']=['one']
        with self.assertRaises(ContractError):PlatformProfiles(self.ws).check(profile,packet,self.disclosure())
        with self.assertRaises(ContractError):PlatformProfiles(self.ws,today=lambda:bangkok_today()+timedelta(days=8)).check(profile,self.service.packet(job),self.disclosure())
        bad=self.disclosure();bad.update(classification='generative-content')
        with self.assertRaises(ContractError):self.service.prepare(job,profile_path=profile,disclosure=bad)
    def test_fixture_media_cannot_receive_production_platform_readiness(self):
        profile=self.profile();raw=decode_json(self.ws.read_bytes(profile));raw['scope']='production';self.ws.path(profile).write_bytes(encode_json(raw));job=self.metadata()
        with self.assertRaises(ContractError):self.service.prepare(job,profile_path=profile,disclosure=self.disclosure())
    def test_upload_disabled_authorized_transfer_and_portal_receipt(self):
        adapter=Adapter();service,request,_=self.upload(adapter)
        with self.assertRaises(ContractError):service.send(request)
        self.assertEqual(adapter.calls,[]);self.authorize(service,request);self.assertEqual(service.send(request)['state'],'transferred_pending_portal')
        self.assertEqual(len(adapter.calls),1);self.assertFalse(service.status(request)['submitted'])
        with self.assertRaises(ContractError):service.send(request)
        packet=service.packet(request);result=service.reconcile(request,actor='fixture human',reason='Mock Portal receipt',confirmed_binding=packet['binding'],outcome='uploaded',evidence=self.rights)
        self.assertEqual(result['state'],'uploaded');self.assertFalse(result['submitted'])
        recorded=service.record_external_status(request,actor='fixture human',reason='Human submitted in mock Portal',confirmed_binding=packet['binding'],status='submitted',evidence=self.rights)
        self.assertTrue(recorded['submitted']);self.assertEqual(len(adapter.calls),1)
    def test_upload_uncertainty_is_durable_and_never_retried(self):
        service,request,_=self.upload(Adapter('raise'));self.authorize(service,request)
        result=service.send(request);self.assertEqual(result['state'],'unknown');self.assertNotIn('FAKE-SENSITIVE',str(result))
        with Repository(self.ws) as reopened:
            fresh=Uploads(reopened,Adapter());self.assertEqual(fresh.status(request)['state'],'unknown')
            with self.assertRaises(ContractError):fresh.send(request)
    def test_crash_after_sending_record_is_unknown_before_network_retry(self):
        service,request,_=self.upload();self.authorize(service,request);real=service._event
        def stop(packet,state,**details):
            result=real(packet,state,**details)
            if state=='sending':raise OSError('simulate crash')
            return result
        with patch.object(service,'_event',side_effect=stop):
            with self.assertRaises(OSError):service.send(request)
        self.assertEqual(service.status(request)['state'],'unknown')
        with self.assertRaises(ContractError):service.send(request)
    def test_expired_changed_account_or_file_blocks_upload(self):
        service,request,_=self.upload();self.authorize(service,request);service.clock=lambda:1501
        with self.assertRaises(ContractError):service.send(request)
        service.clock=lambda:1000;packet=service.packet(request);self.ws.path(packet['value']['file']['path']).write_bytes(b'changed')
        with self.assertRaises(ContractError):service.send(request)
        self.assertEqual(service.adapter.calls,[])
    def test_upload_fixture_profile_cannot_use_real_adapter(self):
        service,request,_=self.upload();self.authorize(service,request);service.adapter.is_fixture=False
        with self.assertRaises(ContractError):service.send(request)
    def test_batch_duplicates_cancel_restart_and_isolation(self):
        batches=Batches(self.repo);proposal=intake_fixtures.proposal()
        with self.assertRaises(ContractError):batches.create([proposal,proposal],label='duplicate')
        second=deepcopy(proposal);second['seed']+=5;second['summary']+=' unique';second['visual']['palette']='orange copper'
        batch=batches.create([proposal,second],label='fixture batch');batches.cancel(batch,0,actor='fixture human',reason='hold')
        result=batches.step(batch);self.assertEqual(result['members'][0]['state'],'cancelled');self.assertEqual(result['members'][1]['state'],'waiting_reference')
        first=result['members'][1]['concept'];self.assertEqual(batches.step(batch)['members'][1]['concept'],first)
        batches.resume_member(batch,0,actor='fixture human');result=batches.step(batch)
        self.assertIn(result['members'][0]['state'],('blocked','waiting_reference'));self.assertEqual(result['members'][1]['concept'],first)
    def test_expansion_does_not_enable_unproven_or_loop_transition(self):
        library=ExpansionLibrary(self.ws);self.assertEqual(len(library.readiness()['types']),10);self.assertTrue(all(not t['enabled'] for t in library.readiness()['types']))
        proposal={'id':'transition-effects','version':'v001','clip_kind':'loop','techniques':['analytic'],'cache_policy':'not-needed','rights_evidence':[],'compatibility':[],'acceptance_evidence':[]}
        with self.assertRaises(ContractError):library.propose(proposal)
    def test_master_pack_synonyms_are_not_exported_twice(self):
        from stock_video_studio.keywords import KeywordLibrary
        library=KeywordLibrary(self.ws,self.repo.catalog)
        library.preserve_source('fixture-terms',b'cybersecurity, cyber security',label='synthetic terms',dimension='categories',scope_id='cybersecurity')
        term={'id':'cybersecurity','canonical':'cybersecurity','meaning_th':'ความปลอดภัยไซเบอร์','use_when':['depicted in final video'],
              'avoid_when':['unrelated footage'],'evidence_required':['final video'],'synonyms':['cyber security'],'examples':[]}
        draft=library.create_draft('fixture-master',dimension='categories',scope_id='cybersecurity',source_ids=['fixture-terms'],terms=[term],changes_th='จัดระเบียบคำจำลอง')
        review=library.advance(draft,status='review_required');library.approve(review,pack_version='v001',selected_ids=['cybersecurity'],reviewer='fixture human',confirmed_digest=library.review_digest(review))
        self.data['keywords'][0]['pack']={'dimension':'categories','scope_id':'cybersecurity','version':'v001'}
        self.data['keywords'][1]['text']='cyber security'
        with self.assertRaises(ContractError):self.service.request(self.render_id,self.hd_id,self.data)
        self.data['keywords'][1]['text']='data protection';job=self.metadata()
        impact=self.service.impacts('catalog/keywords/categories/cybersecurity/v001.json')
        self.assertEqual(impact['affected'][0]['job_id'],job);self.assertFalse(impact['automatic_changes'])
    def test_technical_rebind_retains_english_but_inherits_later_rejection(self):
        job=self.metadata();new=self.service.rebind(job,self.render_id,self.hd_id,actor='fixture human',reason='Same verified scene and text')
        self.assertEqual(self.service.approved(new)[0]['title'],self.service.packet(job)['title'])
        self.review(job,'rejected')
        with self.assertRaises(ContractError):self.service.approved(new)
    def test_overview_reconciles_its_own_interrupted_replace(self):
        job=self.metadata();path=self.service.overview(job);old=self.ws.read_bytes(path)
        self.data['description']='An abstract digital tunnel glows in motion.';new=self.metadata()
        with patch('stock_video_studio.metadata.os.replace',side_effect=OSError('synthetic interruption')):
            with self.assertRaises(OSError):self.service.overview(new)
        self.assertEqual(self.ws.read_bytes(path),old);self.service.overview(new)
        self.assertIn(b'abstract digital tunnel',self.ws.read_bytes(path))
    def test_adobe_csv_maps_short_copy_filename_and_preserves_order(self):
        import csv
        service,request,_=self.upload();result=service.csv(request);rows=list(csv.reader(StringIO(self.ws.read_bytes(result['csv']['path']).decode())))
        self.assertEqual(rows[0],['Filename','Title','Keywords']);self.assertLessEqual(len(rows[1][0]),30)
        self.assertEqual(rows[1][2],'cybersecurity, data protection, tunnel, digital, animation')
        self.assertEqual(service.adapter.calls,[])
    def test_stale_policy_blocks_send_but_unknown_receipt_stays_reconcilable(self):
        service,request,job=self.upload(Adapter('unknown'));self.authorize(service,request);service.send(request)
        prep=service._preparation(service.packet(request)['value']['preparation'])[0];path=prep['platform']['profile']['path']
        raw=decode_json(self.ws.read_bytes(path));raw['notes']='changed after authorization';self.ws.path(path).write_bytes(encode_json(raw))
        self.assertEqual(service.status(request)['state'],'unknown')
        packet=service.packet(request,readiness=False)
        self.assertEqual(service.reconcile(request,actor='fixture human',reason='Mock Portal observation',confirmed_binding=packet['binding'],outcome='not_found',evidence=self.rights)['state'],'not_found')
        with self.assertRaises(ContractError):service.send(request)
    def test_restore_preserves_metadata_batch_and_remote_uncertainty(self):
        from stock_video_studio.backup import BackupService
        service,request,job=self.upload(Adapter('unknown'));self.authorize(service,request);service.send(request);self.service.overview(job)
        backup=BackupService(self.ws);snapshot=backup.create(quiesced=True);destination=backup.restore(snapshot,destination='runtime/restores/phase-7-drill')
        with Repository(Workspace(self.ws.path(destination))) as restored:
            self.assertTrue(restored.integrity_check());self.assertEqual(Uploads(restored).status(request)['state'],'unknown')
            self.assertEqual(Metadata(restored).approved(job)[0]['title'],self.service.packet(job)['title'])
    def test_direct_metadata_finish_cannot_fabricate_human_review(self):
        job=self.metadata(False);packet=self.service.packet(job);flow=self.service.flow;flow.resume(job,actor='fixture human')
        claim=flow.claim('fixture',process_identity='fixture',job_id=job)
        flow.record_checks(job,claim['claim_token'],technical_pass=True,visual='pass',report_artifact=packet['report_artifact'],outputs={'metadata':packet['bundle_artifact']})
        with self.assertRaises(ContractError):flow.finish(job,claim['claim_token'])
        flow.fail(job,claim['claim_token'],reason='fixture stop')
    def test_curl_credentials_use_stdin_and_unknown_timeout_stops_child(self):
        # Archived protocol regression only: child processes remain mocked.
        patcher=patch('stock_video_studio.uploads.AUTOMATED_UPLOADS_ENABLED',True);patcher.start();self.addCleanup(patcher.stop)
        adapter=object.__new__(CurlSFTP);adapter.ws=self.ws;adapter.executable=Path(sys.executable)
        adapter.credential_file=Mock();adapter.credential_file.stat.return_value=Mock(st_size=100,st_mode=0o100600)
        adapter.credential_file.read_bytes.return_value=encode_json({'user':'fixture-user','password':'TEST-ONLY-FAKE-PASSWORD'})
        account={'alias':'fixture','host':'example.invalid','port':22,'host_key_sha256':'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=','user_sha256':digest(b'fixture-user')}
        process=Mock(returncode=0);process.poll.return_value=0
        preflight=Mock(returncode=78);preflight.poll.return_value=0
        with patch.object(adapter,'capability',return_value=__import__('hashlib').sha256(adapter.executable.read_bytes()).hexdigest()),patch('stock_video_studio.uploads.subprocess.Popen',side_effect=[preflight,process]) as popen:
            result=adapter.upload('assets/completion-fixture-rights.txt','fixture.mp4',account)
            self.assertEqual(result['transfer'],'completed');self.assertNotIn('TEST-ONLY-FAKE-PASSWORD',str(popen.call_args))
            self.assertIn(b'TEST-ONLY-FAKE-PASSWORD',process.communicate.call_args.args[0]);self.assertIn('--hostpubsha256',popen.call_args.args[0]);self.assertEqual(popen.call_args.args[0][1],'-q')
        preflight.returncode=0
        with patch.object(adapter,'capability',return_value='fixture'),patch('stock_video_studio.uploads.subprocess.Popen',return_value=preflight) as popen:
            self.assertEqual(adapter.upload('assets/completion-fixture-rights.txt','fixture.mp4',account)['transfer'],'unknown');self.assertEqual(popen.call_count,1)
        process.poll.return_value=None;process.communicate.side_effect=__import__('subprocess').TimeoutExpired('curl',65)
        with patch.object(adapter,'capability',return_value='fixture'),patch('stock_video_studio.uploads.subprocess.Popen',return_value=process):
            self.assertEqual(adapter.upload('assets/completion-fixture-rights.txt','fixture.mp4',account)['transfer'],'unknown');process.terminate.assert_called();process.wait.assert_called()

    def test_metadata_commit_gap_never_reuses_a_previous_package_check(self):
        job=self.metadata(False)
        with patch.object(self.service.flow,'record_checks',side_effect=OSError('synthetic check commit gap')):
            with self.assertRaises(OSError):self.service.build(job)
        with self.assertRaises(ContractError):self.service.packet(job)
        self.service.flow.resume(job,actor='fixture human');self.service.build(job)
        self.assertEqual(self.service.flow.job(job)['status'],'waiting_input')

    def test_technique_claim_needs_actual_scene_binding(self):
        self.data['keywords'][-1]['claim']='technique'
        self.data['keywords'][-1]['evidence']=['production: label alone is insufficient']
        with self.assertRaises(ContractError):self.service.request(self.render_id,self.hd_id,self.data)
        self.data['keywords'][-1]['production_evidence']=[self.rights]
        with self.assertRaises(ContractError):self.service.request(self.render_id,self.hd_id,self.data)
        scene=decode_json(self.service.flow.job(self.render_id)['specification'])['inputs']['scene']['path']
        self.data['keywords'][-1]['production_evidence']=[binding(self.ws,scene)]
        self.assertIsInstance(self.service.request(self.render_id,self.hd_id,self.data),str)

    def test_reusable_preferences_need_separate_scoped_human_approval(self):
        job=self.metadata();project=self.service.flow.job(job)['project_id']
        self.assertEqual(self.service.preferences(project)['preferences'],[])
        proposal=self.service.preference_proposal(job,dimension='categories',scope_id='cybersecurity',rule_th='ใช้ชื่อที่บรรยายภาพให้สั้น',reason_th='ความชอบที่ใช้ซ้ำได้ในหมวดนี้')
        self.assertEqual(self.service.preferences(project)['preferences'],[])
        with self.assertRaises(ContractError):self.service.preference_approve(proposal['artifact_id'],actor='fixture human',reason='test',confirmed_binding='0'*64)
        self.service.preference_approve(proposal['artifact_id'],actor='fixture human',reason='Confirmed reusable preference',confirmed_binding=proposal['sha256'])
        self.assertEqual(len(self.service.preferences(project)['preferences']),1);self.assertFalse(self.service.preferences(project)['automatic_edits'])
    def test_batch_scheduler_waits_without_reference_or_authorization(self):
        batches=Batches(self.repo);proposal=intake_fixtures.proposal();proposal['summary']+=' unapproved batch';proposal['visual']['palette']='green gold violet'
        batch=batches.create([proposal],label='pending');batches.step(batch)
        callback=Mock();self.assertTrue(batches.run_one(batch,{'render':callback})['waiting_input']);callback.assert_not_called()
        library=ExpansionLibrary(self.ws,self.repo)
        path=library.propose({'id':'wave-loop','version':'v001','clip_kind':'loop','techniques':['analytic'],'cache_policy':'not-needed','rights_evidence':[self.rights],'compatibility':[self.rights],'acceptance_evidence':[self.rights]})
        with self.assertRaises(ContractError):library.approve(path,scene_job=self.source.base.scene,preview_job=self.source.base.job,actor='fixture human',reason='synthetic is not real',confirmed_binding=binding(self.ws,path)['sha256'])
        self.assertTrue(all(not t['enabled'] for t in library.readiness()['types']))
    def test_cli_metadata_mutations_share_guards_and_real_upload_rejects_fixture(self):
        def document(data):
            path='runtime/cli-fixtures/'+uuid4().hex+'.json';self.ws.create_bytes(path,encode_json(data));return path
        def call(*args):
            out=StringIO();err=StringIO()
            with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.root),*args])
            return code,json.loads(out.getvalue()+err.getvalue())
        code,result=call('metadata','request',self.render_id,'--hd-job',self.hd_id,'--file',document(self.data));self.assertEqual(code,0,result);job=result['result']['job_id']
        code,result=call('metadata','build',job);self.assertEqual(code,0,result);packet=result['result']
        receipt={'actor':'fixture human','reason':'Synthetic English review','decision':'approved','binding':packet['binding'],'checklist':{key:True for key in FLAGS}}
        code,result=call('metadata','review',job,'--file',document(receipt));self.assertEqual(code,0,result)
        code,result=call('metadata','prepare',job);self.assertEqual(code,0,result)
        # A real CLI adapter can never send a fixture profile, even with a matching mock authorization.
        service,request,_=self.upload();self.authorize(service,request)
        with patch('stock_video_studio.uploads.CurlSFTP.upload') as network:
            code,result=call('upload','send',request,'--credentials','/outside-workspace/absent-credentials.json','--curl',sys.executable,'--execute-authorized-upload')
            self.assertEqual(code,2,result);network.assert_not_called()

    def test_manual_package_csv_and_human_status_need_no_account_or_transport(self):
        job=self.metadata();preparation=self.service.prepare(job,profile_path=self.profile(),disclosure=self.disclosure())
        service=ManualUploads(self.repo)
        with patch('stock_video_studio.uploads.subprocess.Popen') as process:
            request=service.request(preparation['artifact_id'],variant='native');packet=service.packet(request)
            csv=service.csv(request);self.assertTrue(self.ws.path(csv['csv']['path']).is_file())
            self.assertEqual(service.status(request)['state'],'manual_pending')
            with self.assertRaises(ContractError):service.send(request)
            with self.assertRaises(ContractError):CurlSFTP.upload(object.__new__(CurlSFTP),'unused','unused',{})
            with self.assertRaises(ContractError):Uploads(self.repo,Mock(is_fixture=False)).send('unused')
            uploaded=service.record(request,actor='fixture human',reason='Manual mock Portal upload',confirmed_binding=packet['binding'],status='uploaded',evidence=self.rights)
            self.assertFalse(uploaded['submitted']);self.assertFalse(uploaded['network_used'])
            result=service.record(request,actor='fixture human',reason='Human submitted in mock Portal',confirmed_binding=packet['binding'],status='submitted',evidence=self.rights)
            self.assertTrue(result['submitted']);process.assert_not_called()
        self.assertEqual(list((self.root/'runtime/intake/upload-accounts').glob('*')),[])
    def test_manual_cli_excludes_send_authorize_and_account_setup(self):
        for args in (['upload','send','unused'],['upload','authorize','unused'],['upload','account-propose','--file','unused']):
            with redirect_stdout(StringIO()),redirect_stderr(StringIO()):self.assertEqual(main(['--workspace',str(self.root),*args]),2)
        before=set(self.root.rglob('*'));output=StringIO()
        with patch('stock_video_studio.uploads.subprocess.run') as process,redirect_stdout(output):
            self.assertEqual(main(['--workspace',str(self.root),'upload','readiness']),0);process.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())['result']['mode'],'manual-only');self.assertEqual(set(self.root.rglob('*')),before)

    def test_cli_no_submit_and_readonly_inspection_no_files(self):
        job=self.metadata();before=set(self.root.rglob('*'))
        out=StringIO();err=StringIO()
        with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.root),'metadata','inspect',job])
        self.assertEqual(code,0);self.assertEqual(set(self.root.rglob('*')),before)
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()):self.assertEqual(main(['--workspace',str(self.root),'upload','submit']),2)


if __name__=='__main__':unittest.main()
