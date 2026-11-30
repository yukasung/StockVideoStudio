"""Stage/lease tests with synthetic registered artifacts and no render adapters."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_repository as repository_fixtures
from test_repository import H, U
from stock_video_studio.configuration import ContractError, digest, encode_json, decode_json
from stock_video_studio.projects import Output
from stock_video_studio.repository import Repository
from stock_video_studio.workflow import Workflow, STAGES


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.base=repository_fixtures.RepositoryTests(methodName='runTest');self.base.setUp()
        self.addCleanup(self.base.doCleanups)
        self.repo=self.base.repo;self.ws=self.base.ws;self.root=self.base.root
        model=replace(self.base.model,revision=replace(self.base.model.revision,scope_evidence_sha256=H(4)))
        portrait=replace(model.presentations[0],id=U(),aspect='9:16',camera_id='portrait',render_width=2160,render_height=3840)
        self.base.model=replace(model,presentations=(*model.presentations,portrait),
                                outputs=(*model.outputs,Output(U(),portrait.id,1080,1920,'h264',H(7))))
        self.model=self.base.model
        self.backup=Workflow.install(self.repo,quiesced=True)
        self.base.register()
        self.time=[1000.0]
        self.flow=Workflow(self.repo,clock=lambda:self.time[0])
        self.scene_job=None;self.scene_outputs=None

    def input(self,label,data=None):
        raw=data or label.encode()
        relative='runtime/workflow-inputs/'+uuid4().hex+'.txt'
        self.ws.create_bytes(relative,raw)
        return {'path':relative,'sha256':digest(raw)}

    def bound(self,artifact_id):
        row=self.repo._intent(artifact_id)
        return {'path':row['path'],'sha256':row['expected_sha256']}

    def approve(self,job_id,gate=None,decision='approved'):
        gates=(gate,) if gate else STAGES[self.flow.job(job_id)['stage']][2]
        for item in gates:
            self.flow.decide(job_id,gate=item,actor='synthetic human',decision=decision,reason='fixture confirmation',
                             confirmed_binding=self.flow.review_binding(job_id,item))

    def scene(self,approved=True):
        job=self.flow.enqueue(self.model.project.id,stage='scene',scope_id=self.model.revision.id,
                    inputs={k:self.input(k) for k in ('concept','reference','plan')},versions={'python':'3.12.15'})
        if approved:self.approve(job)
        return job

    def artifact(self,job,label,data=None,kind=None):
        raw=data or label.encode()
        relative=self.model.project.relative_dir+'/cache/'+job['id']+'/'+uuid4().hex+'-'+label+'.txt'
        intent=self.repo.begin_artifact(self.model.project.id,revision_id=job['effective_revision'],
                    kind=kind or label,relative=relative,expected_sha256=digest(raw),expected_bytes=len(raw),
                    stage_key=job['input_key'],scope_kind=job['scope_kind'],scope_id=job['scope_id'],role=label)
        self.repo.write_artifact(intent,raw)
        return intent

    def checks(self,claim,technical=True,visual='pass'):
        outputs={label:self.artifact(claim,label) for label in STAGES[claim['stage']][4]}
        report=self.artifact(claim,'validation-report')
        self.flow.record_checks(claim['id'],claim['claim_token'],technical_pass=technical,visual=visual,
                                report_artifact=report,outputs=outputs)
        return outputs

    def complete(self,job_id):
        claim=self.flow.claim('test-worker',process_identity='test-process-'+U())
        self.assertIsNotNone(claim)
        self.assertEqual(claim['id'],job_id)
        outputs=self.checks(claim)
        self.flow.finish(job_id,claim['claim_token'])
        return outputs

    def scene_ready(self):
        if self.scene_job is None:
            self.scene_job=self.scene();self.scene_outputs=self.complete(self.scene_job)
        return self.scene_job,self.scene_outputs

    def render_ready(self,presentation=None,approve=True):
        presentation=presentation or self.model.presentations[0]
        scene,outputs=self.scene_ready();scene_input=self.bound(outputs['scene'])
        preview=self.flow.enqueue(self.model.project.id,stage='preview',scope_id=presentation.id,
                    inputs={'scene':scene_input},versions={'blender':'synthetic'},dependencies=[scene])
        preview_outputs=self.complete(preview)
        sample=self.flow.enqueue(self.model.project.id,stage='sample',scope_id=presentation.id,
                    inputs={'scene':scene_input,'preview':self.bound(preview_outputs['preview'])},
                    parameters={'sample_frames':3},versions={'blender':'synthetic'},dependencies=[preview])
        sample_outputs=self.complete(sample)
        render=self.flow.enqueue(self.model.project.id,stage='render',scope_id=presentation.id,
                    inputs={'scene':scene_input,'preview':self.bound(preview_outputs['preview']),
                            'estimate':self.bound(sample_outputs['estimate'])},
                    versions={'blender':'synthetic'},dependencies=[preview,sample])
        if approve:self.approve(render)
        return render,preview,sample

    def next_revision(self,**changes):
        before=self.repo.snapshot(self.model.project.id)
        r=replace(before.revision,id=U(),number=before.revision.number+1,parent_id=before.revision.id,**changes)
        return replace(before,revision=r,shots=tuple(replace(s,revision_id=r.id) for s in before.shots))

    def test_migration_backup_reopens_v1_and_workflow_reopens_v2(self):
        with Repository(self.ws,self.backup) as saved:
            self.assertEqual(saved.db.execute('PRAGMA user_version').fetchone()[0],1)
        with Repository(self.ws) as reopened:
            Workflow(reopened)
            self.assertTrue(reopened.integrity_check())
        with self.assertRaises(ContractError):Workflow.install(self.repo,quiesced=True)

    def test_duplicate_plan_returns_same_job_and_missing_approval_waits(self):
        job=self.scene(approved=False);record=self.flow.job(job)
        duplicate=self.flow.enqueue(self.model.project.id,stage='scene',scope_id=self.model.revision.id,
                   inputs=decode_json(record['specification'])['inputs'],versions={'python':'3.12.15'})
        self.assertEqual(job,duplicate)
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.assertEqual(self.flow.job(job)['status'],'waiting_input')
        self.assertFalse(self.repo.db.in_transaction)
        self.approve(job)
        self.assertEqual(self.flow.claim('worker',process_identity='proc')['id'],job)

    def test_rejected_or_stale_confirmation_cannot_start(self):
        job=self.scene(approved=False)
        with self.assertRaises(ContractError):
            self.flow.decide(job,gate='plan',actor='human',decision='approved',reason='yes',confirmed_binding='stale')
        self.approve(job);self.approve(job,gate='plan',decision='rejected')
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        spec=decode_json(self.flow.job(job)['specification'])
        (self.root/spec['inputs']['reference']['path']).write_bytes(b'changed')
        with self.assertRaises(ContractError):self.flow.review_binding(job,'reference')
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))

    def test_required_prerequisites_and_unknown_stages(self):
        for stage in ('render','submit','upload'):
            with self.assertRaises(ContractError):
                self.flow.enqueue(self.model.project.id,stage=stage,scope_id=self.model.presentations[0].id,
                                  inputs={},versions={'tool':'fixture'})

    def test_single_worker_claim_and_fencing_tokens(self):
        first=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        with Repository(self.ws) as other:
            flow=Workflow(other)
            self.assertIsNone(flow.claim('another-worker',process_identity='another-process'))
        with self.assertRaises(ContractError):self.flow.heartbeat(first,U())
        self.flow.heartbeat(first,claim['claim_token'])
        self.flow.fail(first,claim['claim_token'],reason='fixture fail')
        self.flow.resume(first,actor='human')
        second=self.flow.claim('worker',process_identity='new-process')
        self.assertNotEqual(claim['claim_token'],second['claim_token'])
        with self.assertRaises(ContractError):self.flow.fail(first,claim['claim_token'],reason='late worker')

    def test_cancel_running_requires_acknowledged_stop_before_resume(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        self.flow.cancel(job,actor='human',reason='stop')
        self.assertEqual(self.flow.job(job)['status'],'running')
        self.assertIsNone(self.flow.claim('other',process_identity='other'))
        with self.assertRaises(ContractError):self.flow.resume(job,actor='human')
        with self.assertRaises(ContractError):self.flow.finish(job,claim['claim_token'])
        self.flow.acknowledge_cancel(job,claim['claim_token'])
        self.assertEqual(self.flow.resume(job,actor='human'),'queued')
        self.assertEqual(self.flow.claim('worker',process_identity='again')['attempt'],2)

    def test_cancel_queued_never_claimed_until_explicit_resume(self):
        job=self.scene();self.flow.cancel(job,actor='human',reason='pause')
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.flow.resume(job,actor='human')
        self.assertEqual(self.flow.claim('worker',process_identity='proc')['id'],job)

    def test_lease_expiry_requires_process_probe_and_explicit_resume(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='persisted-identity',lease_seconds=10)
        self.time[0]+=11
        self.assertIsNone(self.flow.claim('other',process_identity='other'))
        for state in ('alive','unknown'):
            self.assertEqual(self.flow.recover_expired(job,probe=lambda identity:state),'running')
        self.assertEqual(self.flow.recover_expired(job,probe=lambda identity:'dead'),'interrupted')
        self.assertIsNone(self.flow.claim('other',process_identity='other'))
        with self.assertRaises(ContractError):self.flow.finish(job,claim['claim_token'])
        self.flow.resume(job,actor='human')
        self.assertEqual(self.flow.claim('worker',process_identity='again')['attempt'],2)

    def test_technical_failure_cannot_receive_artistic_exception(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        self.checks(claim,technical=False,visual='review_required')
        with self.assertRaises(ContractError):self.flow.review_binding(job,'artistic-exception')
        with self.assertRaises(ContractError):self.flow.finish(job,claim['claim_token'])
        self.assertEqual(self.flow.job(job)['status'],'running')

    def test_artistic_exception_is_bound_to_exact_check(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        self.checks(claim,visual='review_required')
        with self.assertRaises(ContractError):self.flow.finish(job,claim['claim_token'])
        self.approve(job,gate='artistic-exception')
        self.flow.finish(job,claim['claim_token'])
        self.assertEqual(self.flow.job(job)['status'],'succeeded')

    def test_new_attempt_cannot_finish_using_prior_attempt_checks(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        self.checks(claim)
        self.flow.fail(job,claim['claim_token'],reason='interrupted after checks')
        self.flow.resume(job,actor='human')
        newer=self.flow.claim('worker',process_identity='new-proc')
        with self.assertRaises(ContractError):self.flow.finish(job,newer['claim_token'])

    def test_render_needs_preview_and_budget_approvals(self):
        render,preview,sample=self.render_ready(approve=False)
        self.approve(render,gate='preview')
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.approve(render,gate='budget')
        self.complete(render)
        self.assertEqual(self.flow.resume(render,actor='human'),'reused')

    def test_corrupt_completed_output_is_not_reused_or_forwarded(self):
        scene,outputs=self.scene_ready()
        row=self.repo._intent(outputs['scene'])
        (self.root/row['path']).write_bytes(b'corrupted')
        self.assertEqual(self.flow.resume(scene,actor='human'),'queued')
        newer=self.flow.claim('worker',process_identity='rebuild')
        self.assertEqual(newer['id'],scene)
        self.assertEqual(newer['attempt'],2)
        self.checks(newer);self.flow.finish(scene,newer['claim_token'])
        self.assertEqual((self.root/row['path']).read_bytes(),b'corrupted')

    def test_record_checks_requires_bound_registered_outputs(self):
        scene=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        with self.assertRaises(ContractError):
            self.flow.record_checks(scene,claim['claim_token'],technical_pass=True,visual='pass',
                                    report_artifact=U(),outputs={'scene':U()})

    def test_sample_and_render_cannot_use_scene_unrelated_to_preview(self):
        scene,outputs=self.scene_ready()
        p=self.model.presentations[0]
        preview=self.flow.enqueue(self.model.project.id,stage='preview',scope_id=p.id,
                  inputs={'scene':self.bound(outputs['scene'])},versions={'tool':'fixture'},dependencies=[scene])
        preview_out=self.complete(preview)
        sample=self.flow.enqueue(self.model.project.id,stage='sample',scope_id=p.id,
                  inputs={'scene':self.input('wrong-scene'),'preview':self.bound(preview_out['preview'])},
                  versions={'tool':'fixture'},dependencies=[preview])
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.assertEqual(self.flow.job(sample)['status'],'waiting_input')

    def test_new_script_needs_explicit_gate_and_scene_dependency(self):
        script=self.flow.enqueue(self.model.project.id,stage='new-script',scope_id=self.model.revision.id,
                 inputs={k:self.input(k) for k in ('plan','proposal')},versions={'python':'3.12.15'})
        self.approve(script,gate='plan')
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.approve(script,gate='new-script');self.complete(script)
        with self.assertRaises(ContractError):
            self.flow.enqueue(self.model.project.id,stage='scene',scope_id=self.model.revision.id,
                inputs={k:self.input(k) for k in ('concept','reference','plan')},
                parameters={'requires_new_script':True},versions={'tool':'fixture'})

    def test_frame_inventory_reuses_only_matching_intact_frames(self):
        render,_,_=self.render_ready()
        claim=self.flow.claim('worker',process_identity='proc')
        a=self.artifact(claim,'frame-one');b=self.artifact(claim,'frame-two')
        report=self.artifact(claim,'validation-report')
        self.flow.record_frame(render,claim['claim_token'],frame_index=1,artifact_id=a,report_artifact=report)
        self.flow.record_frame(render,claim['claim_token'],frame_index=2,artifact_id=b,report_artifact=report)
        self.flow.fail(render,claim['claim_token'],reason='interruption')
        self.flow.resume(render,actor='human')
        self.assertEqual(self.flow.reusable_frames(render),{1:a,2:b})
        (self.root/self.repo._intent(b)['path']).write_bytes(b'broken')
        self.assertEqual(self.flow.reusable_frames(render),{1:a})
        claim=self.flow.claim('worker',process_identity='new-proc')
        with self.assertRaises(ContractError):
            self.flow.record_frame(render,claim['claim_token'],frame_index=301,artifact_id=a,report_artifact=report)

    def test_shared_change_invalidates_jobs_and_does_not_overwrite_files(self):
        render,_,_=self.render_ready();outputs=self.complete(render)
        original=self.repo._intent(outputs['video']);raw=self.ws.read_bytes(original['path'])
        after=self.next_revision(shared_sha256=H(8),scene_sha256=H(9))
        self.flow.apply_revision(after)
        self.assertEqual(self.flow.job(render)['status'],'invalidated')
        self.assertEqual(self.ws.read_bytes(original['path']),raw)
        with self.assertRaises(ContractError):self.flow.resume(render,actor='human')
        with self.assertRaises(ContractError):self.repo.add_revision(after)

    def test_camera_only_preserves_other_aspect_results_and_approvals(self):
        landscape,_,_=self.render_ready();self.complete(landscape)
        portrait,_,_=self.render_ready(self.model.presentations[1]);self.complete(portrait)
        after=self.next_revision(scene_sha256=H(9),scope_evidence_sha256=H(9))
        after=replace(after,presentations=(after.presentations[0],replace(after.presentations[1],camera_sha256=H(8))))
        self.flow.apply_revision(after,scopes_verified=True)
        self.assertEqual(self.flow.job(portrait)['status'],'invalidated')
        self.assertEqual(self.flow.job(landscape)['status'],'succeeded')
        self.assertEqual(self.flow.resume(landscape,actor='human'),'reused')

    def test_revision_changes_require_workers_stopped(self):
        job=self.scene();self.flow.claim('worker',process_identity='proc')
        with self.assertRaises(ContractError):self.flow.apply_revision(self.next_revision(metadata_sha256=H(9)))
        self.assertEqual(self.repo.snapshot(self.model.project.id).revision.id,self.model.revision.id)

    def test_metadata_edit_preserves_render_but_invalidates_metadata_job(self):
        render,_,_=self.render_ready();render_outputs=self.complete(render)
        metadata=self.flow.enqueue(self.model.project.id,stage='metadata',scope_id=self.model.presentations[0].id,
                  inputs={'video':self.bound(render_outputs['video'])},versions={'metadata':'fixture'},dependencies=[render])
        self.complete(metadata)
        after=self.next_revision(metadata_sha256=H(8))
        self.flow.apply_revision(after)
        self.assertEqual(self.flow.job(metadata)['status'],'invalidated')
        self.assertEqual(self.flow.job(render)['status'],'succeeded')
        self.assertEqual(self.flow.resume(render,actor='human'),'reused')

    def test_prepare_needs_approved_exact_metadata(self):
        render,_,_=self.render_ready();render_outputs=self.complete(render)
        metadata=self.flow.enqueue(self.model.project.id,stage='metadata',scope_id=self.model.presentations[0].id,
                  inputs={'video':self.bound(render_outputs['video'])},versions={'metadata':'fixture'},dependencies=[render])
        metadata_outputs=self.complete(metadata)
        prepare=self.flow.enqueue(self.model.project.id,stage='prepare',scope_id=self.model.outputs[0].id,
                  inputs={'video':self.bound(render_outputs['video']),'metadata':self.bound(metadata_outputs['metadata'])},
                  versions={'package':'fixture'},dependencies=[metadata,render])
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.approve(prepare,gate='metadata')
        self.complete(prepare)
        self.assertEqual(self.flow.job(prepare)['status'],'succeeded')

    def test_explicit_migration_failure_rolls_back_and_retains_backup(self):
        from stock_video_studio.workflow_schema import WORKFLOW_SCHEMA
        import sqlite3
        with Repository(self.ws,'runtime/unmigrated.sqlite3',create=True) as baseline:
            with self.assertRaises(ContractError):Workflow(baseline)
            before=list((self.root/'runtime/migrations').glob('*.sqlite3'))
            with patch('stock_video_studio.workflow.WORKFLOW_SCHEMA',(*WORKFLOW_SCHEMA,'INVALID DDL')):
                with self.assertRaises(sqlite3.OperationalError):Workflow.install(baseline,quiesced=True)
            self.assertEqual(baseline.db.execute('PRAGMA user_version').fetchone()[0],1)
            self.assertFalse(baseline.db.execute("SELECT 1 FROM sqlite_master WHERE name='workflow_jobs'").fetchone())
            self.assertTrue(baseline.integrity_check())
            self.assertEqual(len(list((self.root/'runtime/migrations').glob('*.sqlite3'))),len(before)+1)

    def test_new_checks_make_old_artistic_exception_stale(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        self.checks(claim,visual='review_required');self.approve(job,gate='artistic-exception')
        self.checks(claim,visual='review_required')
        with self.assertRaises(ContractError):self.flow.finish(job,claim['claim_token'])

    def test_process_cancel_recovery_never_resumes_without_user(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc',lease_seconds=1)
        self.flow.cancel(job,actor='human',reason='stop')
        self.time[0]+=2
        self.assertEqual(self.flow.recover_expired(job,probe=lambda identity:'dead'),'cancelled')
        self.assertIsNone(self.flow.claim('other',process_identity='other'))
        self.flow.resume(job,actor='human')
        self.assertIsNotNone(self.flow.claim('other',process_identity='other'))

    def test_real_concurrent_claims_have_one_winner(self):
        import threading
        job=self.scene();barrier=threading.Barrier(2);results=[];errors=[]
        def contender(name):
            try:
                with Repository(self.ws) as repo:
                    flow=Workflow(repo);barrier.wait(timeout=10)
                    claim=flow.claim(name,process_identity=name)
                    results.append(claim['id'] if claim else None)
            except BaseException as error:errors.append(error)
        threads=[threading.Thread(target=contender,args=(name,)) for name in ('one','two')]
        for thread in threads:thread.start()
        for thread in threads:thread.join(timeout=15)
        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(errors,[])
        self.assertEqual(results.count(job),1)
        self.assertEqual(results.count(None),1)

    def test_real_worker_exit_preserves_claim_until_verified_recovery(self):
        import subprocess,json
        job=self.scene()
        code="""
import os,sys,json
sys.path.insert(0,sys.argv[1])
from stock_video_studio.repository import Repository
from stock_video_studio.workspace import Workspace
from stock_video_studio.workflow import Workflow
repo=Repository(Workspace(sys.argv[2]))
flow=Workflow(repo,clock=lambda:1000)
flow.claim('child',process_identity=json.dumps({'pid':os.getpid(),'nonce':sys.argv[3]}),lease_seconds=1)
os._exit(0)
"""
        nonce=U()
        child=subprocess.Popen([sys.executable,'-B','-c',code,str(ROOT/'src'),str(self.root),nonce],
                                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        _,stderr=child.communicate(timeout=20)
        self.assertEqual(child.returncode,0,stderr)
        self.assertEqual(self.flow.job(job)['status'],'running')
        self.time[0]=1002
        def probe(identity):
            actual=json.loads(identity)
            # A Windows venv launcher may spawn the managed interpreter, so its
            # Popen PID need not equal the PID recorded by the actual worker.
            return 'dead' if actual.get('nonce')==nonce and type(actual.get('pid')) is int and child.poll() is not None else 'unknown'
        self.assertEqual(self.flow.recover_expired(job,probe=probe),'interrupted')
        self.assertIsNone(self.flow.claim('other',process_identity='other'))

    def test_new_estimate_keeps_exact_preview_approval_but_requires_new_budget(self):
        render,preview,_=self.render_ready();self.complete(render)
        spec=decode_json(self.flow.job(render)['specification'])
        sample=self.flow.enqueue(self.model.project.id,stage='sample',scope_id=self.model.presentations[0].id,
              inputs={k:spec['inputs'][k] for k in ('scene','preview')},parameters={'sample_frames':5},
              versions={'blender':'synthetic'},dependencies=[preview])
        estimate=self.complete(sample)
        inputs={**spec['inputs'],'estimate':self.bound(estimate['estimate'])}
        newer=self.flow.enqueue(self.model.project.id,stage='render',scope_id=self.model.presentations[0].id,
              inputs=inputs,versions={'blender':'synthetic'},dependencies=[preview,sample])
        self.assertTrue(self.flow._approved(self.flow.job(newer),'preview'))
        self.assertIsNone(self.flow.claim('worker',process_identity='proc'))
        self.approve(newer,gate='budget');self.complete(newer)

    def test_metadata_approval_shared_across_hd_4k_but_conversion_required(self):
        render,_,_=self.render_ready();render_out=self.complete(render)
        metadata=self.flow.enqueue(self.model.project.id,stage='metadata',scope_id=self.model.presentations[0].id,
            inputs={'video':self.bound(render_out['video'])},versions={'metadata':'fixture'},dependencies=[render])
        meta_out=self.complete(metadata)
        inputs={'video':self.bound(render_out['video']),'metadata':self.bound(meta_out['metadata'])}
        native=self.flow.enqueue(self.model.project.id,stage='prepare',scope_id=self.model.outputs[0].id,
            inputs=inputs,versions={'package':'fixture'},dependencies=[render,metadata])
        self.approve(native);self.complete(native)
        with self.assertRaises(ContractError):
            self.flow.enqueue(self.model.project.id,stage='prepare',scope_id=self.model.outputs[1].id,
                inputs=inputs,versions={'package':'fixture'},dependencies=[render,metadata])
        convert=self.flow.enqueue(self.model.project.id,stage='convert',scope_id=self.model.outputs[1].id,
            inputs={'video':inputs['video']},versions={'ffmpeg':'fixture'},dependencies=[render])
        hd_out=self.complete(convert)
        hd=self.flow.enqueue(self.model.project.id,stage='prepare',scope_id=self.model.outputs[1].id,
            inputs={**inputs,'video':self.bound(hd_out['video'])},versions={'package':'fixture'},
            dependencies=[render,metadata,convert])
        self.assertTrue(self.flow._approved(self.flow.job(hd),'metadata'))
        self.complete(hd)

    def test_encoding_profile_change_preserves_frames_and_text_but_stales_budget(self):
        render,_,_=self.render_ready();self.complete(render)
        after=self.next_revision()
        after=replace(after,outputs=(replace(after.outputs[0],profile_sha256=H(9)),*after.outputs[1:]))
        report=self.flow.apply_revision(after)
        self.assertEqual(report.frame_presentations,())
        job=self.flow.job(render)
        self.assertEqual(job['status'],'succeeded')
        self.assertTrue(self.flow._approved(job,'preview'))
        self.assertFalse(self.flow._approved(job,'budget'))
        self.assertEqual(self.flow.resume(render,actor='human'),'reused')

    def test_preserved_pending_preview_can_use_historical_scene_evidence(self):
        scene,outputs=self.scene_ready();presentation=self.model.presentations[0]
        preview=self.flow.enqueue(self.model.project.id,stage='preview',scope_id=presentation.id,
            inputs={'scene':self.bound(outputs['scene'])},versions={'blender':'fixture'},dependencies=[scene])
        after=self.next_revision(scene_sha256=H(9),scope_evidence_sha256=H(9))
        after=replace(after,presentations=(after.presentations[0],replace(after.presentations[1],camera_sha256=H(8))))
        self.flow.apply_revision(after,scopes_verified=True)
        self.assertEqual(self.flow.job(scene)['status'],'invalidated')
        self.complete(preview)
        self.assertEqual(self.flow.job(preview)['status'],'succeeded')
        with self.assertRaises(ContractError):
            self.flow.enqueue(self.model.project.id,stage='preview',scope_id=after.presentations[1].id,
                inputs={'scene':self.bound(outputs['scene'])},versions={'blender':'fixture'},dependencies=[scene])

    def test_cross_aspect_dependency_is_rejected(self):
        render,preview,sample=self.render_ready();self.complete(render)
        spec=decode_json(self.flow.job(render)['specification'])
        with self.assertRaises(ContractError):
            self.flow.enqueue(self.model.project.id,stage='render',scope_id=self.model.presentations[1].id,
                inputs=spec['inputs'],versions={'blender':'synthetic'},dependencies=[preview,sample])

    def test_manifest_reports_workflow_state_without_claim_credentials(self):
        job=self.scene();claim=self.flow.claim('worker',process_identity='proc')
        value=self.repo.manifest(self.model.project.id)
        row=next(row for row in value['workflow_jobs'] if row['id']==job)
        self.assertEqual(row['status'],'running')
        self.assertNotIn('claim_token',row)
        self.assertEqual(value['production_validation'],'not_performed')

    def test_no_automatic_database_install_and_no_credentials_in_parameters(self):
        with self.assertRaises(ContractError):Workflow.install(self.repo,quiesced=False)
        with self.assertRaises(ContractError):
            self.flow.enqueue(self.model.project.id,stage='scene',scope_id=self.model.revision.id,
                  inputs={k:self.input(k) for k in ('concept','reference','plan')},
                  parameters={'api_key':'must-not-store'},versions={'tool':'fixture'})


if __name__=='__main__':unittest.main()
