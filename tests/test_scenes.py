"""Phase 3 guard/protocol fixtures. Mock reports are NEVER Blender certification."""
from copy import deepcopy
from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch, Mock
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_intake as intake_fixtures
from stock_video_studio.blender import (BlenderRunner, Cancelled, binding, capability, probe, reserve,
                                        settings, motions, verify_smoke, WORKER, MATH)
from stock_video_studio.blender_scripts.scene_math import phase, value, physical_state
from stock_video_studio.configuration import ContractError, decode_json, digest, encode_json
from stock_video_studio.repository import Repository
from stock_video_studio.scenes import ScenePlans, SceneExecutor, readiness
from stock_video_studio.templates import Templates, definition
from stock_video_studio.workspace import WorkspaceError
from stock_video_studio.workflow import Workflow

BUILD={'version':[4,5,0],'build_hash':'SYNTHETIC-PROTOCOL-NOT-REAL-BLENDER','bundled_python':'3.11.0',
       'engine_id':'BLENDER_EEVEE_NEXT','view_transform':'AgX','look':'None'}


def config(kind='loop'):
    return {'frames':12,'fps_num':30,'fps_den':1,'clip_kind':kind,'width':3840,'height':2160,
            'engine_id':BUILD['engine_id'],'view_transform':'AgX','look':'None','exposure':0}


def motion(obj='SVS_Control',kind='rotation'):
    return {'object':obj,'kind':kind,'axis':2,'base':0,'amplitude':2,'cycles':1}


def template_definition():
    return {'schema_version':1,'id':'tunnel','version':'v001','settings':config(),'motion':[motion()],
            'parameters':{'SVS_Control':{'base':[-10,10],'amplitude':[0,5],'cycles':[1,3]}},
            'loop_strategy':'Analytic rotation; endpoint pose equality only, temporal review deferred.'}


class ProtocolFixtureRunner:
    """Test injection only. Public CLI has no fake-provider switch."""
    def __init__(self,ws):self.ws=ws;self.calls=[];self.extra_dependency=False;self.broken_endpoint=False;self.callback=None;self.external_outputs=False
    def identity(self):return {'executable_sha256':digest(b'SYNTHETIC-FIXTURE'), 'worker':binding(self.ws,WORKER),'math':binding(self.ws,MATH)}
    def run(self,request,*,timeout=30,tick=None):
        self.calls.append(request['action'])
        if self.callback:self.callback(request)
        if tick:tick(999999)
        result={'schema_version':1,'action':request['action'],'ok':True,'build':deepcopy(BUILD)}
        inventory={'dependencies':['texture.png'] if request['action']=='inspect' else [],'animated_blocks':[],
                   'drivers':0,'simulation':[],'objects':['SVS_Control'],'camera':'Camera'}
        if self.extra_dependency:inventory['dependencies']=['unlisted.png']
        if self.external_outputs:inventory['external_output_nodes']=['unsafe file-output node']
        if request['action']=='inspect':result['inventory']=inventory
        if request['action']=='build':
            target=Path(request['output']).relative_to(self.ws.root).as_posix()
            self.ws._create(target,b'BLENDER-v300 SYNTHETIC PROTOCOL BYTES; NOT A REAL BLENDER FILE')
            result.update(inventory=inventory,scene=request['output'],configured=request['settings'])
        if request['action']=='smoke':
            images=[];frames=[1,request['settings']['frames']+1 if request['settings']['clip_kind']=='loop' else request['settings']['frames']]
            for frame in frames:
                path=Path(request['output'])/f'smoke-{frame}.png';self.ws._create(path.relative_to(self.ws.root).as_posix(),intake_fixtures.png())
                images.append(str(path))
            matrix=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
            states=[{'fixture-object':matrix},{'fixture-object':matrix.copy()}]
            if self.broken_endpoint:states[1]['fixture-object'][0]=2
            result.update(inventory=inventory,smoke={'images':images,'frames':frames,'endpoint_transforms':states,
                          'scope':'SYNTHETIC TEST PROTOCOL; NO ACTUAL RENDER'})
        path=Path(request['report']).relative_to(self.ws.root).as_posix();self.ws._create(path,encode_json(result))
        return {'result':result,'report':binding(self.ws,path),'tool':self.identity()}


class SceneTests(unittest.TestCase):
    def setUp(self):
        base=intake_fixtures.IntakeTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        self.base=base;self.repo=base.repo;self.ws=base.ws;self.root=base.root
        for path in (WORKER,MATH,'config/defaults.json'):self.ws.create_bytes(path,(ROOT/path).read_bytes())
        self.runner=ProtocolFixtureRunner(self.ws);self.capability=probe(self.ws,self.runner)
        self.templates=Templates(self.ws,self.runner);self.plans=ScenePlans(self.repo,self.runner)

    def source(self,rights='confirmed'):
        relative='assets/source-fixture-'+uuid4().hex
        self.ws.create_bytes(relative+'/Tunnel.blend',b'BLENDER-v300 SYNTHETIC SOURCE PROTOCOL BYTES ONLY')
        self.ws.create_bytes(relative+'/texture.png',intake_fixtures.png())
        manifest={'schema_version':1,'entrypoint':'Tunnel.blend','rights_status':rights,
                  'rights_evidence':'Synthetic fixtures only; not a production license.',
                  'files':[{'path':name,'sha256':binding(self.ws,relative+'/'+name)['sha256'],
                            'rights_evidence':'Synthetic test-only bytes'} for name in ('Tunnel.blend','texture.png')]}
        return relative,manifest

    def master(self,rights='confirmed'):
        source,inventory=self.source(rights);intake=self.templates.import_source(source,inventory)
        review=self.templates.inspect(intake,template_definition(),self.capability)
        manifest=self.templates.promote(review,actor='synthetic human',reason='Test protocol approval only',
                                          confirmed_binding=self.templates.review_binding(review))
        return manifest,review,intake,source

    def plan(self,adapter='template',approved=True):
        proposal=intake_fixtures.proposal('Synthetic Phase 3 '+uuid4().hex)
        if adapter!='template':proposal.update(route='procedural',clip_kind='start-end' if adapter=='object-reveal' else 'loop')
        concept=self.base.propose(proposal);_,_,candidate,_=self.base.candidate(concept);self.base.approve(candidate)
        manifest=self.master()[0] if adapter=='template' else None
        control=motion() if adapter=='template' else motion('SVS_Subject','reveal') if adapter=='object-reveal' else motion('SVS_Pivot')
        value={'schema_version':1,'adapter':adapter,'capability':self.capability,'template_manifest':manifest,
               'settings':config(proposal['clip_kind']),'motion':[control],
               'budget':{'seconds':60,'bytes':64*1024*1024},
               'quality_checks':['dependencies','periodic-state','reference-fidelity','preview-human-review'],
               'route_rationale':'Synthetic approved fixture route, no production claim.'}
        plan=self.plans.propose(self.base.request,value)
        approval=self.plans.approve(plan,actor='synthetic human',reason='fixture combined review',
                                    confirmed_binding=self.plans.review_binding(plan)) if approved else None
        return plan,approval,value

    def allocate(self,adapter='template'):
        plan,approval,value=self.plan(adapter);return self.plans.allocate(plan,approval,slug='fixture-scene'),plan,value

    def test_readiness_blocks_without_tools_reference_or_template(self):
        with patch('stock_video_studio.scenes.shutil.which',return_value=None):result=readiness(self.ws)
        self.assertFalse(result['blender_available']);self.assertFalse(result['phase_3_accepted'])
        self.assertEqual(len(result['blockers']),3)
        self.assertFalse((self.root/'projects').exists())
        with self.assertRaises(ContractError):BlenderRunner(self.ws,str(self.root/'missing-blender'))

    def test_source_copies_preserve_layout_hashes_and_originals(self):
        source,inventory=self.source();before={n:self.ws.read_bytes(source+'/'+n) for n in ('Tunnel.blend','texture.png')}
        path=self.templates.import_source(source,inventory);record=self.templates.intake(path)
        for item in record['files']:
            self.assertEqual(self.ws.read_bytes(item['copy']['path']),before[item['path']])
            self.assertEqual(self.ws.read_bytes(source+'/'+item['path']),before[item['path']])
        self.assertNotIn('inspect',self.runner.calls)

    def test_missing_hash_mismatch_traversal_and_linked_source_rejected(self):
        source,inventory=self.source()
        bad=deepcopy(inventory);bad['files'][0]['sha256']='0'*64
        with self.assertRaises(ContractError):self.templates.import_source(source,bad)
        bad=deepcopy(inventory);bad['files'][0]['path']='../escape.blend'
        with self.assertRaises(WorkspaceError):self.templates.import_source(source,bad)
        try:(self.root/source/'linked.png').symlink_to(self.root/source/'texture.png')
        except (OSError,NotImplementedError) as error:self.skipTest('Symlink creation unavailable: '+str(error))
        bad=deepcopy(inventory);bad['files'][1]['path']='linked.png'
        with self.assertRaises(WorkspaceError):self.templates.import_source(source,bad)
        with self.assertRaises(ContractError):self.templates.import_source('missing',inventory)

    def test_external_source_requires_explicit_read_scope(self):
        external=ROOT/'runtime/template-external-tests'/uuid4().hex;external.mkdir(parents=True)
        (external/'Tunnel.blend').write_bytes(b'SYNTHETIC external source bytes')
        inventory={'schema_version':1,'entrypoint':'Tunnel.blend','rights_status':'confirmed','rights_evidence':'fixture only',
                   'files':[{'path':'Tunnel.blend','sha256':digest((external/'Tunnel.blend').read_bytes()),'rights_evidence':'fixture only'}]}
        with self.assertRaises(ContractError):self.templates.import_source(external,inventory)
        before=(external/'Tunnel.blend').read_bytes();self.templates.import_source(external,inventory,allow_external=True)
        self.assertEqual((external/'Tunnel.blend').read_bytes(),before)

    def test_inspect_blocks_unlisted_dependencies(self):
        source,inventory=self.source();intake=self.templates.import_source(source,inventory);self.runner.extra_dependency=True
        with self.assertRaises(ContractError):self.templates.inspect(intake,template_definition(),self.capability)
        self.assertFalse((self.root/'templates').exists())

    def test_unresolved_rights_or_stale_binding_prevents_promotion(self):
        source,inventory=self.source('unresolved');intake=self.templates.import_source(source,inventory)
        review=self.templates.inspect(intake,template_definition(),self.capability)
        with self.assertRaises(ContractError):self.templates.promote(review,actor='human',reason='test',confirmed_binding='0'*64)
        with self.assertRaises(ContractError):self.templates.promote(review,actor='human',reason='test',confirmed_binding=self.templates.review_binding(review))
        self.assertFalse((self.root/'templates').exists())

    def test_immutable_master_version_and_workspace_write_protection(self):
        manifest,review,_,_=self.master();master=self.templates.load(manifest);before=self.ws.read_bytes(master['files'][0]['artifact']['path'])
        with self.assertRaises(ContractError):self.templates.promote(review,actor='human',reason='again',confirmed_binding=self.templates.review_binding(review))
        with self.assertRaises(WorkspaceError):self.ws.create_bytes(master['files'][0]['artifact']['path'],b'replace')
        self.assertEqual(self.ws.read_bytes(master['files'][0]['artifact']['path']),before)

    def test_changed_master_or_toolchain_blocks_reuse(self):
        manifest,_,_,_=self.master();record=self.templates.load(manifest)
        (self.root/record['files'][0]['artifact']['path']).write_bytes(b'fixture corruption simulation')
        with self.assertRaises(ContractError):self.templates.load(manifest)
        (self.root/MATH).write_text('# changed adapter\n')
        with self.assertRaises(ContractError):capability(self.ws,self.capability,self.runner)

    def test_reference_and_plan_approval_required_before_allocation(self):
        value={'schema_version':1,'adapter':'template','capability':self.capability,'template_manifest':'missing',
               'settings':config(),'motion':[motion()],'budget':{'seconds':60,'bytes':64*1024*1024},
               'quality_checks':['dependencies','periodic-state','reference-fidelity','preview-human-review'],'route_rationale':'test'}
        with self.assertRaises(ContractError):self.plans.propose(self.base.request,value)
        self.assertFalse((self.root/'projects').exists())
        plan,_,_=self.plan(approved=False)
        with self.assertRaises((ContractError,TypeError)):self.plans.allocate(plan,plan,slug='no-approval')
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM projects').fetchone()[0],0)

    def test_scene_template_copy_registration_and_technical_only_completion(self):
        allocation,plan,value=self.allocate();manifest=decode_json(self.ws.read_bytes(plan))['value']['template_manifest']
        master=self.templates.load(manifest);before=[binding(self.ws,i['artifact']['path']) for i in master['files']]
        result=SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertEqual(result['state'],'succeeded');self.assertEqual(result['visual_review'],'pending-phase-4')
        self.assertEqual(Workflow(self.repo).job(allocation['job_id'])['status'],'succeeded')
        self.assertEqual([binding(self.ws,i['artifact']['path']) for i in master['files']],before)
        intent=self.repo._intent(result['scene_artifact']);self.assertEqual(self.repo.artifact_status(intent['id']),'registered_verified')
        self.assertTrue((self.root/result['manifest']).is_file())
        final=self.root/intent['path'];self.assertTrue((final.parent/'source/texture.png').is_file())
        self.assertTrue((self.root/result['proof']['relocation']/'source/texture.png').is_file())
        with self.assertRaises(ContractError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertFalse(list(self.root.rglob('*.mp4')))

    def test_procedural_and_reveal_probe_routes_have_no_fake_template_id(self):
        allocation,plan,_=self.allocate('object-reveal');record=decode_json(self.ws.read_bytes(plan));self.assertIsNone(record['template'])
        result=SceneExecutor(self.repo,self.runner).execute(allocation['job_id']);self.assertEqual(result['state'],'succeeded')
        self.assertEqual(result['proof']['smoke']['result']['smoke']['frames'],[1,12])

    def test_orbit_probe_and_no_silent_template_fallback(self):
        allocation,plan,value=self.allocate('procedural-orbit')
        self.assertIsNone(decode_json(self.ws.read_bytes(plan))['template'])
        self.assertEqual(SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])['state'],'succeeded')
        bad=deepcopy(value);bad['adapter']='template';bad['template_manifest']='missing'
        with self.assertRaises(ContractError):self.plans.propose(self.base.request,bad)

    def test_failed_process_retains_attempt_and_requires_resume(self):
        allocation,_,_=self.allocate()
        original=self.runner.run
        def failed(request,**kwargs):
            if request['action']=='build':raise OSError('synthetic child failure')
            return original(request,**kwargs)
        with patch.object(self.runner,'run',side_effect=failed):
            with self.assertRaises(OSError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        flow=Workflow(self.repo);self.assertEqual(flow.job(allocation['job_id'])['status'],'failed')
        before=list(self.root.glob('projects/*/*/revisions/r001/staging/*'));self.assertEqual(len(before),1)
        with self.assertRaises(ContractError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        flow.resume(allocation['job_id'],actor='human');SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertEqual(len(list(self.root.glob('projects/*/*/revisions/r001/staging/*'))),2)

    def test_cancel_during_process_is_acknowledged_without_completion(self):
        allocation,_,_=self.allocate();flow=Workflow(self.repo)
        def cancel(request):
            if request['action']=='build':flow.cancel(allocation['job_id'],actor='human',reason='stop fixture')
        self.runner.callback=cancel
        result=SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertEqual(result['state'],'cancelled');self.assertEqual(flow.job(allocation['job_id'])['status'],'cancelled')
        self.assertEqual(self.repo.db.execute("SELECT COUNT(*) FROM workflow_results").fetchone()[0],0)

    def test_broken_endpoint_blocks_scene_success(self):
        allocation,_,_=self.allocate();self.runner.broken_endpoint=True
        with self.assertRaises(ContractError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertEqual(Workflow(self.repo).job(allocation['job_id'])['status'],'failed')

    def test_stale_reference_blocks_claim_and_no_project_files_created(self):
        allocation,_,_=self.allocate();candidate=self.repo.db.execute('SELECT id FROM reference_candidates').fetchone()[0]
        self.base.intake.analyze(candidate,intake_fixtures.analysis(eevee_feasible=False))
        with self.assertRaises(ContractError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertFalse((self.root/'projects').exists())

    def test_motion_math_periodicity_duration_and_nonperiodic_reveal(self):
        for count in (12,300,301):
            self.assertEqual(phase(1,count),phase(count+1,count));self.assertNotEqual(phase(count,count),phase(1,count))
            for kind in ('rotation','oscillation'):
                item=motion(kind=kind);self.assertEqual(physical_state(1,count,item),physical_state(count+1,count,item))
        reveal=motion(kind='reveal');self.assertNotEqual(value(1,12,reveal),value(12,12,reveal))
        self.assertEqual(value(12,12,reveal),2)

    def test_strict_settings_parameters_and_loop_contract(self):
        for key,wrong in (('engine_id','CYCLES'),('frames',True),('width',1920),('fps_den',0),('clip_kind','many-shots')):
            bad=config();bad[key]=wrong
            with self.assertRaises(ContractError):settings(bad,BUILD)
        for wrong in (1.5,0,True):
            bad=motion();bad['cycles']=wrong
            with self.assertRaises(ContractError):motions([bad],'loop')
        with self.assertRaises(ContractError):motions([motion(kind='reveal')],'loop')
        bad=template_definition();bad['parameters']['SVS_Control']['cycles']=[2,4]
        with self.assertRaises(ContractError):definition(bad,BUILD)

    def test_runner_command_disables_autoexec_and_terminates_on_cancel(self):
        runner=BlenderRunner(self.ws,sys.executable)
        with self.ws._writer():
            prefix=reserve(self.ws,'runtime/jobs/runner-test-'+uuid4().hex)
            request={'action':'probe','attempt_root':str(self.ws.path(prefix)),'report':str(self.ws.path(prefix+'/report.json'))}
            process=Mock();process.pid=999999;process.poll.return_value=None
            with patch('stock_video_studio.blender.subprocess.Popen',return_value=process) as popen,patch('stock_video_studio.blender.os.killpg',create=True) as kill:
                with self.assertRaises(Cancelled):runner.run(request,tick=lambda pid:(_ for _ in ()).throw(Cancelled()))
                command=popen.call_args.args[0]
                self.assertIn('--disable-autoexec',command);self.assertIn('--factory-startup',command);self.assertIn('--python-exit-code',command)
                self.assertNotIn('--enable-autoexec',command);process.wait.assert_called()
                if os.name!='nt':kill.assert_called()

    def test_targeted_claim_does_not_claim_an_earlier_job(self):
        allocation,_,_=self.allocate('procedural-orbit');flow=Workflow(self.repo)
        original=flow.job(allocation['job_id']);spec=decode_json(original['specification'])
        later=flow.enqueue(original['project_id'],stage='scene',scope_id=original['scope_id'],inputs=spec['inputs'],
                           parameters={'test_only':'other job'},versions={'fixture':'v1'})
        for gate in ('reference','plan'):
            flow.decide(later,gate=gate,actor='synthetic human',decision='approved',reason='fixture',confirmed_binding=flow.review_binding(later,gate))
        claim=flow.claim('fixture',process_identity='fixture',job_id=later)
        self.assertEqual(claim['id'],later);self.assertEqual(flow.job(original['id'])['status'],'queued')
        flow.fail(later,claim['claim_token'],reason='fixture stopped')

    def test_occupied_final_scene_is_not_adopted_or_overwritten(self):
        from uuid import UUID
        allocation,_,_=self.allocate('procedural-orbit');fixed=UUID('11111111-1111-4111-8111-111111111111')
        model=self.repo.snapshot(allocation['project_id'])
        target=model.project.relative_dir+'/revisions/r001/scenes/'+str(fixed)+'/scene.blend'
        self.ws.create_bytes(target,b'protected fixture original')
        with patch('stock_video_studio.scenes.uuid4',return_value=fixed):
            with self.assertRaises(ContractError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertEqual(self.ws.read_bytes(target),b'protected fixture original')
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM artifacts').fetchone()[0],0)

    def test_disk_budget_block_preserves_unstarted_scene(self):
        allocation,_,_=self.allocate('procedural-orbit')
        with patch('stock_video_studio.scenes.shutil.disk_usage',return_value=Mock(free=0)):
            with self.assertRaises(ContractError):SceneExecutor(self.repo,self.runner).execute(allocation['job_id'])
        self.assertFalse((self.root/'projects').exists())
        self.assertEqual(Workflow(self.repo).job(allocation['job_id'])['status'],'failed')

    def test_generic_scene_review_required_does_not_get_technical_exemption(self):
        allocation,_,_=self.allocate('procedural-orbit');flow=Workflow(self.repo)
        original=flow.job(allocation['job_id']);spec=decode_json(original['specification'])
        generic=flow.enqueue(original['project_id'],stage='scene',scope_id=original['scope_id'],inputs=spec['inputs'],
                             parameters={'fixture':'generic'},versions={'fixture':'v1'})
        for gate in ('reference','plan'):
            flow.decide(generic,gate=gate,actor='fixture human',decision='approved',reason='fixture',confirmed_binding=flow.review_binding(generic,gate))
        claim=flow.claim('fixture',process_identity='fixture',job_id=generic)
        def artifact(role,kind,data):
            item=self.repo.begin_artifact(claim['project_id'],revision_id=claim['effective_revision'],kind=kind,
                relative=self.repo.snapshot(claim['project_id']).project.relative_dir+'/fixture/'+uuid4().hex+'.txt',
                expected_sha256=digest(data),expected_bytes=len(data),stage_key=claim['input_key'],
                scope_kind=claim['scope_kind'],scope_id=claim['scope_id'],role=role)
            self.repo.write_artifact(item,data);return item
        scene=artifact('scene','scene',b'fixture');report=artifact('report','validation-report',b'{}')
        flow.record_checks(generic,claim['claim_token'],technical_pass=True,visual='review_required',report_artifact=report,outputs={'scene':scene})
        with self.assertRaises(ContractError):flow.finish(generic,claim['claim_token'])
        flow.fail(generic,claim['claim_token'],reason='fixture stopped')

    def test_runner_timeout_retains_attempt_and_stops_child(self):
        runner=BlenderRunner(self.ws,sys.executable)
        with self.ws._writer():
            prefix=reserve(self.ws,'runtime/jobs/timeout-test-'+uuid4().hex)
            request={'action':'probe','attempt_root':str(self.ws.path(prefix)),'report':str(self.ws.path(prefix+'/report.json'))}
            process=Mock();process.pid=999999;process.poll.return_value=None
            with patch('stock_video_studio.blender.subprocess.Popen',return_value=process),patch('stock_video_studio.blender.os.killpg',create=True),patch('stock_video_studio.blender.time.monotonic',side_effect=[0,10]):
                with self.assertRaises(OSError):runner.run(request,timeout=1)
                process.wait.assert_called()
            self.assertTrue(list(self.ws.path(prefix).glob('process-*.json')))
            self.assertTrue(list(self.ws.path(prefix).glob('process-*.log')))

    def test_runner_success_and_malformed_report_contract(self):
        runner=BlenderRunner(self.ws,sys.executable)
        for valid in (True,False):
            with self.ws._writer():
                prefix=reserve(self.ws,'runtime/jobs/protocol-'+uuid4().hex)
                request={'action':'probe','attempt_root':str(self.ws.path(prefix)),'report':str(self.ws.path(prefix+'/report.json'))}
                process=Mock();process.pid=999999;process.poll.return_value=0;process.returncode=0
                def launch(*args,**kwargs):
                    payload={'schema_version':1,'action':'probe','ok':True,'build':BUILD} if valid else []
                    self.ws._create(prefix+'/report.json',encode_json(payload));return process
                with patch('stock_video_studio.blender.subprocess.Popen',side_effect=launch):
                    if valid:self.assertEqual(runner.run(request)['result']['build'],BUILD)
                    else:
                        with self.assertRaises(ContractError):runner.run(request)

    def test_variant_plan_freezes_source_and_collection(self):
        original,original_plan,value=self.allocate();source_concept=self.base.intake.status(self.base.request)['concept_id']
        request=self.repo.create_request('Synthetic variant')
        proposal=intake_fixtures.proposal('Synthetic minor variant');proposal['visual']['subject']='different spacing of protective rings'
        concept=self.base.intake.propose(request,proposal,source_concept_id=source_concept,changes=['ring spacing'])
        self.base.intake.decide_concept(concept,actor='synthetic human',decision='proceed',reason='fixture changes approved',confirmed_binding=self.base.intake.concept_binding(concept))
        _,_,candidate,_=self.base.candidate(concept);self.base.approve(candidate)
        plan=self.plans.propose(request,value)
        approval=self.plans.approve(plan,actor='synthetic human',reason='fixture plan approved',confirmed_binding=self.plans.review_binding(plan))
        allocated=self.plans.allocate(plan,approval,slug='fixture-variant')
        origin=self.repo.snapshot(original['project_id']);variant=self.repo.snapshot(allocated['project_id'])
        self.assertEqual(variant.project.source_project_id,origin.project.id)
        self.assertEqual(variant.project.source_revision_id,origin.revision.id)
        self.assertEqual(variant.project.collection_ids,origin.project.collection_ids)

    def test_interrupted_allocation_reuses_known_project_without_reapproving_rejection(self):
        plan,approval,_=self.plan('procedural-orbit')
        with patch('stock_video_studio.scenes.Workflow.enqueue',side_effect=RuntimeError('fixture stop after registration')):
            with self.assertRaises(RuntimeError):self.plans.allocate(plan,approval,slug='recover-allocation')
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM projects').fetchone()[0],1)
        allocated=self.plans.allocate(plan,approval,slug='recover-allocation')
        self.assertTrue(allocated['reused_allocation'])
        again=self.plans.allocate(plan,approval,slug='recover-allocation');self.assertEqual(again['job_id'],allocated['job_id'])
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM workflow_decisions').fetchone()[0],2)
        flow=Workflow(self.repo);flow.decide(allocated['job_id'],gate='plan',actor='synthetic human',decision='rejected',
             reason='later rejection',confirmed_binding=flow.review_binding(allocated['job_id'],'plan'))
        with self.assertRaises(ContractError):self.plans.allocate(plan,approval,slug='recover-allocation')
        self.assertFalse(flow._approved(flow.job(allocated['job_id']),'plan'))
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM projects').fetchone()[0],1)

    def test_passive_inventory_does_not_require_unknown_control_names(self):
        source,inventory=self.source();intake=self.templates.import_source(source,inventory)
        result=self.templates.inventory(intake,self.capability)
        self.assertFalse(result['verified']);self.assertIn('SVS_Control',result['properties']['objects'])
        self.assertNotIn('build',self.runner.calls);self.assertNotIn('smoke',self.runner.calls)
        self.assertFalse((self.root/'templates').exists())

    def test_source_file_output_nodes_block_before_render(self):
        source,inventory=self.source();intake=self.templates.import_source(source,inventory)
        self.runner.external_outputs=True
        packet=self.templates.inventory(intake,self.capability)
        self.assertTrue(packet['properties']['external_output_nodes'])
        with self.assertRaises(ContractError):self.templates.inspect(intake,template_definition(),self.capability)
        self.assertNotIn('build',self.runner.calls);self.assertNotIn('smoke',self.runner.calls)
        self.assertFalse((self.root/'templates').exists())

    def test_actual_blender_reopen_and_smoke_pending(self):
        executable=os.environ.get('SVS_BLENDER_TEST_EXECUTABLE')
        if not executable:self.skipTest('Actual Blender unavailable; no installation or real render certification.')
        runner=BlenderRunner(self.ws,executable)
        # The separate real integration path uses only synthetic test references, never production approvals.
        capability_path=probe(self.ws,runner);info=capability(self.ws,capability_path,runner)
        self.assertIn(info['engine_id'],('BLENDER_EEVEE_NEXT','BLENDER_EEVEE'))
        from stock_video_studio.templates import construct
        with self.ws._writer():
            for adapter,kind,obj,mkind in (('procedural-orbit','loop','SVS_Pivot','rotation'),('object-reveal','start-end','SVS_Subject','reveal')):
                cfg=config(kind);cfg.update({k:info[k] for k in ('engine_id','view_transform','look')})
                proof=construct(self.ws,runner,'runtime/jobs/actual-'+uuid4().hex,None,cfg,[motion(obj,mkind)],adapter,timeout=60)
                self.assertEqual(len(proof['images']),2)
