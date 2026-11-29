"""SQLite/artifact interruption fixtures retained in ignored runtime/."""
from dataclasses import replace
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from stock_video_studio.configuration import ContractError, decode_json, digest, encode_json
from stock_video_studio.projects import Project, Revision, Shot, Presentation, Output, ProjectSnapshot
from stock_video_studio.repository import Repository
from stock_video_studio.workspace import Workspace, WorkspaceError

U=lambda:str(uuid4())
H=lambda n:str(n)*64


def snapshot():
    p=Project.new('tunnel','cybersecurity',created_at='2026-11-29T00:00:00+00:00')
    r=Revision(U(),p.id,1,None,H(1),H(2),H(3))
    s=Shot(U(),r.id,'loop',300,30,1,H(4))
    v=Presentation(U(),s.id,'16:9','camera',H(5),H(6),3840,2160)
    o=Output(U(),v.id,3840,2160,'h264',H(7))
    return ProjectSnapshot(p,r,(s,),(v,),(o,Output(U(),v.id,1920,1080,'h264',H(7))))


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.root=ROOT/'runtime/repository-tests'/uuid4().hex
        self.root.mkdir(parents=True)
        for name in ('README.md','AGENTS.md','.python-version'):
            (self.root/name).write_bytes((ROOT/name).read_bytes())
        self.ws=Workspace(self.root)
        self.ws.create_bytes('catalog/catalog-v001.json',(ROOT/'catalog/catalog-v001.json').read_bytes())
        self.repo=Repository(self.ws,create=True)
        self.addCleanup(self.repo.close)
        self.model=snapshot()

    def evidence(self,request_id=None):
        request=request_id or self.repo.create_request('synthetic request')
        bindings={}
        for kind in ('concept','reference','plan'):
            path=f'runtime/intake/{request}/{kind}.txt'
            self.ws.create_bytes(path,kind.encode())
            bindings[kind]={'path':path,'sha256':digest(kind.encode())}
        reference=self.repo.record_approval(request,gate='reference',actor='synthetic test user',
                    bindings={k:bindings[k] for k in ('concept','reference')})
        plan=self.repo.record_approval(request,gate='plan',actor='synthetic test user',bindings=bindings)
        return request,reference,plan,bindings

    def register(self):
        request,reference,plan,bindings=self.evidence()
        self.repo.register_project(self.model,request_id=request,reference_approval=reference,plan_approval=plan)
        return request,reference,plan,bindings

    def intent(self,name='artifact.txt',data=b'original',**overrides):
        args=dict(revision_id=self.model.revision.id,kind='scene-description',
                  relative=self.model.project.relative_dir+'/revisions/r001/'+name,
                  expected_sha256=digest(data),expected_bytes=len(data),stage_key=H(9),
                  scope_kind='revision',scope_id=self.model.revision.id,role='scene-description')
        args.update(overrides)
        return self.repo.begin_artifact(self.model.project.id,**args)

    def count(self,table):
        return self.repo.db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]

    def test_explicit_create_reopen_and_foreign_keys(self):
        with Repository(self.ws) as reopened:
            self.assertEqual(reopened.db.execute('PRAGMA foreign_keys').fetchone()[0],1)
            self.assertTrue(reopened.integrity_check())
        with self.assertRaises(FileExistsError):Repository(self.ws,create=True)
        with self.assertRaises(ContractError):Repository(self.ws,'runtime/missing.sqlite3')
        with self.assertRaises(ContractError):Repository(self.ws,'projects/db.sqlite3',create=True)

    def test_future_schema_is_rejected_without_reset(self):
        self.repo.db.execute('PRAGMA user_version=99')
        with self.assertRaises(ContractError):Repository(self.ws)
        self.assertEqual(self.repo.db.execute('PRAGMA user_version').fetchone()[0],99)

    def test_migration_checksum_mismatch_rejected(self):
        # External tampering simulation only, bypassing immutability trigger explicitly.
        self.repo.db.execute('DROP TRIGGER immutable_schema_migrations_update')
        self.repo.db.execute("UPDATE schema_migrations SET checksum='tampered'")
        with self.assertRaises(ContractError):Repository(self.ws)

    def test_transaction_rolls_back_on_exception_and_rejects_nested(self):
        request=U()
        with self.assertRaises(RuntimeError):
            with self.repo.transaction():
                self.repo.db.execute('INSERT INTO requests VALUES(?,?,?)',(request,'test','time'))
                raise RuntimeError('interrupted')
        self.assertEqual(self.count('requests'),0)
        with self.repo.transaction():
            with self.assertRaises(ContractError):
                with self.repo.transaction():pass

    def test_sql_foreign_key_failure_rolls_back(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.repo.transaction():
                self.repo.db.execute('INSERT INTO shots VALUES(?,?)',(U(),U()))
        self.assertEqual(self.count('shots'),0)

    def test_missing_or_wrong_request_approval_blocks_before_project_folder(self):
        request=self.repo.create_request('pending')
        with self.assertRaises(ContractError):
            self.repo.register_project(self.model,request_id=request,reference_approval=U(),plan_approval=U())
        self.assertEqual(self.count('projects'),0)
        self.assertFalse((self.root/self.model.project.relative_dir).exists())
        other,ref,plan,_=self.evidence()
        with self.assertRaises(ContractError):
            self.repo.register_project(self.model,request_id=request,reference_approval=ref,plan_approval=plan)

    def test_changed_reference_blocks_registration(self):
        request,ref,plan,bindings=self.evidence()
        (self.root/bindings['reference']['path']).write_bytes(b'changed')
        with self.assertRaises(ContractError):
            self.repo.register_project(self.model,request_id=request,reference_approval=ref,plan_approval=plan)
        self.assertEqual(self.count('projects'),0)

    def test_project_snapshot_events_and_revision_history_survive_reopen(self):
        self.register()
        before=self.repo.snapshot(self.model.project.id)
        rev=replace(before.revision,id=U(),number=2,parent_id=before.revision.id,metadata_sha256=H(8))
        after=replace(before,revision=rev,shots=tuple(replace(s,revision_id=rev.id) for s in before.shots))
        self.repo.add_revision(after)
        with Repository(self.ws) as reopened:
            self.assertEqual(reopened.snapshot(before.project.id),after)
            self.assertEqual(reopened.snapshot(before.project.id,before.revision.id),before)
            self.assertEqual(reopened.db.execute('SELECT COUNT(*) FROM events').fetchone()[0],2)
            self.assertTrue(reopened.integrity_check())

    def test_revision_insert_failure_rolls_back_project_and_audit(self):
        request,ref,plan,_=self.evidence()
        original=self.repo._insert_revision
        def interrupted(model):
            original(model)
            raise RuntimeError('after rows before commit')
        with patch.object(self.repo,'_insert_revision',side_effect=interrupted):
            with self.assertRaises(RuntimeError):
                self.repo.register_project(self.model,request_id=request,reference_approval=ref,plan_approval=plan)
        for table in ('projects','revisions','shots','presentations','outputs','events'):
            self.assertEqual(self.count(table),0)

    def test_invalid_revision_lineage_and_variant_source_rejected(self):
        request,ref,plan,_=self.evidence()
        variant=replace(self.model,project=replace(self.model.project,source_project_id=U(),source_revision_id=U()))
        with self.assertRaises(ContractError):self.repo.register_project(variant,request_id=request,reference_approval=ref,plan_approval=plan)
        self.repo.register_project(self.model,request_id=request,reference_approval=ref,plan_approval=plan)
        r=replace(self.model.revision,id=U(),number=2,parent_id=U())
        after=replace(self.model,revision=r,shots=tuple(replace(s,revision_id=r.id) for s in self.model.shots))
        with self.assertRaises(ContractError):self.repo.add_revision(after)

    def test_immutable_snapshot_and_event_records(self):
        self.register()
        for sql in ('DELETE FROM events','UPDATE events SET type=\'bad\'',
                    'DELETE FROM revisions','UPDATE approvals SET actor=\'bad\''):
            with self.assertRaises(sqlite3.IntegrityError):self.repo.db.execute(sql)

    def test_artifact_intent_registered_selection_and_hash(self):
        self.register();intent=self.intent()
        self.assertEqual(self.repo.artifact_status(intent),'missing')
        self.repo.write_artifact(intent,b'original')
        self.assertEqual(self.repo.artifact_status(intent),'registered_verified')
        value=self.repo.manifest(self.model.project.id)
        self.assertEqual(value['selections'][0]['artifact_id'],intent)
        self.assertEqual(value['production_validation'],'not_performed')
        self.assertEqual(value['artifacts'][0]['sha256'],digest(b'original'))
        self.assertEqual(self.repo.finalize_artifact(intent),intent)
        with self.assertRaises(FileExistsError):self.repo.write_artifact(intent,b'original')

    def test_unknown_existing_file_and_outside_project_cannot_be_adopted(self):
        self.register()
        relative=self.model.project.relative_dir+'/existing.txt'
        self.ws.create_bytes(relative,b'original')
        for path in (relative,'runtime/outside.txt',self.model.project.relative_dir+'/project.json'):
            with self.assertRaises(ContractError):self.intent(relative=path)
        with self.assertRaises(ContractError):self.intent(scope_id=U())
        self.assertEqual(self.count('artifact_intents'),0)

    def test_wrong_payload_does_not_create_artifact(self):
        self.register();intent=self.intent()
        with self.assertRaises(ContractError):self.repo.write_artifact(intent,b'wrong')
        self.assertEqual(self.repo.artifact_status(intent),'missing')

    def test_file_before_db_commit_can_be_explicitly_reconciled(self):
        self.register();intent=self.intent()
        with patch.object(self.repo,'finalize_artifact',side_effect=RuntimeError('crash')):
            with self.assertRaises(RuntimeError):self.repo.write_artifact(intent,b'original')
        self.assertEqual(self.count('artifacts'),0)
        self.assertEqual(self.repo.artifact_status(intent),'ready_to_reconcile')
        with Repository(self.ws) as reopened:
            reopened.finalize_artifact(intent)
            self.assertEqual(reopened.artifact_status(intent),'registered_verified')

    def test_db_error_during_registration_preserves_file_and_rolls_back_rows(self):
        self.register();intent=self.intent()
        original=self.repo._event
        def fail(project_id,kind,payload):
            if kind=='artifact_registered':raise RuntimeError('event failure')
            return original(project_id,kind,payload)
        with patch.object(self.repo,'_event',side_effect=fail):
            with self.assertRaises(RuntimeError):self.repo.write_artifact(intent,b'original')
        self.assertEqual(self.count('artifacts'),0)
        self.assertEqual(self.count('selections'),0)
        self.assertEqual(self.repo.artifact_status(intent),'ready_to_reconcile')

    def test_partial_changed_and_missing_registered_files_are_not_reused(self):
        self.register();intent=self.intent()
        path=self.root/self.repo._intent(intent)['path']
        self.ws.create_bytes(self.repo._intent(intent)['path'],b'partial')
        self.assertEqual(self.repo.artifact_status(intent),'mismatched')
        with self.assertRaises(ContractError):self.repo.finalize_artifact(intent)
        self.assertEqual(path.read_bytes(),b'partial')
        other=self.intent('good.txt');self.repo.write_artifact(other,b'original')
        (self.root/self.repo._intent(other)['path']).write_bytes(b'changed')
        self.assertEqual(self.repo.artifact_status(other),'registered_changed')
        with self.assertRaises(ContractError):self.repo.finalize_artifact(other)

    def test_manifest_rebuild_after_commit_projection_failure(self):
        self.register()
        with patch.object(self.ws,'create_bytes',side_effect=OSError('projection failure')):
            with self.assertRaises(OSError):self.repo.publish_manifest(self.model.project.id)
        self.assertEqual(self.count('projects'),1)
        path=self.repo.publish_manifest(self.model.project.id)
        self.assertEqual(decode_json(self.ws.read_bytes(path)),decode_json(encode_json(self.repo.manifest(self.model.project.id))))

    def test_manifest_update_preserves_previous_and_rejects_unknown_edit(self):
        self.register();path=self.repo.publish_manifest(self.model.project.id)
        old=self.ws.read_bytes(path)
        intent=self.intent();self.repo.write_artifact(intent,b'original')
        self.repo.publish_manifest(self.model.project.id)
        history=list((self.root/path).parent.glob('project.json.history-*'))
        self.assertEqual([p.read_bytes() for p in history],[old])
        (self.root/path).write_bytes(b'operator edit')
        with self.assertRaises(ContractError):self.repo.publish_manifest(self.model.project.id)
        self.assertEqual((self.root/path).read_bytes(),b'operator edit')
        self.repo.publish_manifest(self.model.project.id,expected_existing_sha256=digest(b'operator edit'))

    def test_manifest_file_before_publication_receipt_is_recoverable(self):
        self.register()
        value=self.repo.manifest(self.model.project.id)
        path=self.model.project.relative_dir+'/project.json'
        self.ws.create_bytes(path,encode_json(value))
        self.assertEqual(self.count('manifest_publications'),0)
        self.repo.publish_manifest(self.model.project.id)
        self.assertEqual(self.count('manifest_publications'),1)

    def test_sqlite_lock_failure_does_not_report_success(self):
        with Repository(self.ws) as other:
            other.db.execute('PRAGMA busy_timeout=1')
            with self.repo.transaction():
                with self.assertRaises(sqlite3.OperationalError):other.create_request('locked')
        self.assertEqual(self.count('requests'),0)

    def test_output_scopes_keep_hd_4k_distinct_and_selection_history_preserved(self):
        self.register()
        for index,output in enumerate(self.model.outputs):
            intent=self.intent(f'final-{index}.txt',scope_kind='output',scope_id=output.id,role='final')
            self.repo.write_artifact(intent,b'original')
        old=self.repo.manifest(self.model.project.id)
        self.assertEqual(len(old['selections']),2)
        replacement=self.intent('final-retry.txt',scope_kind='output',scope_id=self.model.outputs[0].id,role='final')
        self.repo.write_artifact(replacement,b'original')
        value=self.repo.manifest(self.model.project.id)
        self.assertEqual(len(value['selections']),2)
        self.assertEqual(len(value['artifacts']),3)
        self.assertTrue(all(a['file_status']=='registered_verified' for a in value['artifacts']))
        selected=next(s for s in value['selections'] if s['scope_id']==self.model.outputs[0].id)
        self.assertEqual(selected['artifact_id'],replacement)

    def test_real_process_exit_during_artifact_transaction_recovers(self):
        import subprocess
        self.register();intent=self.intent()
        code = """
import os,sys
sys.path.insert(0,sys.argv[1])
from stock_video_studio.workspace import Workspace
from stock_video_studio.repository import Repository
repo=Repository(Workspace(sys.argv[2]))
repo._event=lambda *args: os._exit(23)
repo.write_artifact(sys.argv[3],b'original')
"""
        result=subprocess.run([sys.executable,'-B','-c',code,str(ROOT/'src'),str(self.root),intent],
                              capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,23,result.stderr)
        self.assertEqual(self.count('artifacts'),0)
        self.assertEqual(self.count('selections'),0)
        self.assertEqual(self.repo.artifact_status(intent),'ready_to_reconcile')
        self.repo.finalize_artifact(intent)
        self.assertEqual(self.repo.artifact_status(intent),'registered_verified')
        self.assertTrue(self.repo.integrity_check())

    def test_registered_missing_file_is_reported_not_reused(self):
        self.register();intent=self.intent();self.repo.write_artifact(intent,b'original')
        with patch.object(self.repo,'file_fingerprint',side_effect=FileNotFoundError('missing')):
            self.assertEqual(self.repo.artifact_status(intent),'registered_missing')
            manifest=self.repo.manifest(self.model.project.id)
            self.assertEqual(manifest['artifacts'][0]['file_status'],'registered_missing')
            with self.assertRaises(FileNotFoundError):self.repo.finalize_artifact(intent)

    def test_failed_projection_replace_preserves_old_manifest_and_database(self):
        self.register();path=self.repo.publish_manifest(self.model.project.id)
        old=self.ws.read_bytes(path)
        intent=self.intent();self.repo.write_artifact(intent,b'original')
        with patch('stock_video_studio.workspace.os.replace',side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):self.repo.publish_manifest(self.model.project.id)
        self.assertEqual(self.ws.read_bytes(path),old)
        self.assertEqual(self.repo.artifact_status(intent),'registered_verified')
        self.repo.publish_manifest(self.model.project.id)
        self.assertNotEqual(self.ws.read_bytes(path),old)

    def test_manifest_freshness_is_explicit_and_readonly(self):
        self.register()
        self.assertEqual(self.repo.manifest_status(self.model.project.id),'missing')
        path=self.repo.publish_manifest(self.model.project.id)
        self.assertEqual(self.repo.manifest_status(self.model.project.id),'current')
        self.intent()
        self.assertEqual(self.repo.manifest_status(self.model.project.id),'stale')
        self.repo.publish_manifest(self.model.project.id)
        (self.root/path).write_bytes(b'unknown edit')
        self.assertEqual(self.repo.manifest_status(self.model.project.id),'unrecognized')
        self.assertEqual((self.root/path).read_bytes(),b'unknown edit')

    def test_database_sidecar_symlink_rejected(self):
        target=self.root/'sidecar-target'
        target.write_bytes(b'preserve')
        try:(self.root/'runtime/studio.sqlite3-wal').symlink_to(target)
        except OSError as error:self.skipTest(str(error))
        with self.assertRaises(WorkspaceError):Repository(self.ws)
        self.assertEqual(target.read_bytes(),b'preserve')


if __name__=='__main__':unittest.main()
