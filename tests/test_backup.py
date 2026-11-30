"""Retained synthetic recovery drills; no production files or external services."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_repository as fixtures
import test_workflow as workflow_fixtures
from stock_video_studio.backup import BackupService, _copy
from stock_video_studio.configuration import ContractError, decode_json, digest, encode_json
from stock_video_studio.repository import Repository
from stock_video_studio.workspace import Workspace, WorkspaceError
from stock_video_studio.workflow import Workflow


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.RepositoryTests(methodName='runTest');self.base.setUp()
        self.addCleanup(self.base.doCleanups)
        self.ws=self.base.ws;self.root=self.base.root;self.repo=self.base.repo
        self.service=BackupService(self.ws)

    def create(self,**kwargs):return self.service.create(quiesced=True,**kwargs)

    def test_full_v1_restore_artifacts_history_evidence_and_originals(self):
        self.base.register();intent=self.base.intent();self.repo.write_artifact(intent,b'original')
        for path in ('assets/intake/texture.png','templates/blender/master.blend',
                     'projects/cache/simulation.bin','platforms/adobe/records/record.json'):
            # Fixture-only source construction; production masters remain untouched.
            target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b'synthetic binary')
        before=self.repo.manifest(self.base.model.project.id)
        backup=self.create();manifest=self.service.verify(backup)
        restored=self.service.restore(backup,destination='runtime/restores/drill')
        ws=Workspace(self.root/restored)
        with Repository(ws,read_only=True) as repo:
            self.assertTrue(repo.integrity_check())
            self.assertEqual(repo.manifest(self.base.model.project.id),before)
            self.assertEqual(repo.artifact_status(intent),'registered_verified')
            self.assertEqual(repo.history(),self.repo.history())
        for item in manifest['files']:
            self.assertEqual(digest(ws.read_bytes(item['path'])),item['sha256'])
        self.assertFalse(decode_json(ws.read_bytes('runtime/restore-review.json'))['resume_allowed'])
        self.assertEqual(self.repo.manifest(self.base.model.project.id),before)
        self.assertEqual(self.ws.read_bytes('templates/blender/master.blend'),b'synthetic binary')

    def test_source_only_explicit_and_full_requires_existing_database(self):
        with self.assertRaises(ContractError):self.create(database='runtime/absent.sqlite3')
        self.assertFalse((self.root/'runtime/absent.sqlite3').exists())
        backup=self.create(source_only=True,database='runtime/absent.sqlite3')
        self.assertIsNone(self.service.verify(backup)['database'])
        restored=self.service.restore(backup,destination='runtime/restores/source')
        self.assertFalse((self.root/restored/'runtime/studio.sqlite3').exists())

    def test_explicit_quiescence_required(self):
        with self.assertRaises(ContractError):self.service.create(quiesced=False)
        self.assertFalse((self.root/'runtime/backups').exists())

    def test_secrets_environments_and_recursive_backups_omitted(self):
        for name in ('.env','config/local.json','credentials.json','.venv/lib/file.txt',
                     'src/__pycache__/file.pyc','config/private.json','runtime/jobs/token.json'):
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'{"api_key":"synthetic-secret"}' if name.endswith('.json') else b'secret')
        old=self.create();backup=self.create();manifest=self.service.verify(backup)
        names={f['path'] for f in manifest['files']}
        self.assertFalse(any('backups/' in name or '.venv' in name or '__pycache__' in name for name in names))
        self.assertNotIn('.env',names);self.assertNotIn('config/private.json',names)
        self.assertTrue((self.root/old/'COMPLETE.json').exists())

    def test_backup_existing_directory_never_merged(self):
        path=self.root/'runtime/backups/occupied';path.mkdir(parents=True)
        (path/'original').write_bytes(b'preserve')
        with self.assertRaises(ContractError):self.create(backup_id='occupied')
        self.assertEqual({p.name for p in path.iterdir()},{'original'})

    def test_restore_existing_target_never_overwritten(self):
        backup=self.create();destination='runtime/restores/occupied'
        self.ws.create_bytes(destination+'/original.txt',b'preserve')
        with self.assertRaises(ContractError):self.service.restore(backup,destination=destination)
        self.assertEqual(self.ws.read_bytes(destination+'/original.txt'),b'preserve')

    def test_tampered_payload_rejected_before_restore_target(self):
        backup=self.create();(self.root/backup/'payload/README.md').write_bytes(b'corrupt')
        with self.assertRaises((ContractError,WorkspaceError)):self.service.restore(backup,destination='runtime/restores/corrupt')
        self.assertFalse((self.root/'runtime/restores/corrupt').exists())

    def test_incomplete_or_tampered_receipt_rejected(self):
        backup=self.create();(self.root/backup/'COMPLETE.json').write_bytes(b'{}')
        with self.assertRaises(ContractError):self.service.verify(backup)

    def test_manifest_traversal_rejected_even_with_recomputed_receipt(self):
        backup=self.create();manifest=self.service.verify(backup)
        manifest['files'][0]['path']='../outside'
        raw=encode_json(manifest);(self.root/backup/'manifest.json').write_bytes(raw)
        (self.root/backup/'COMPLETE.json').write_bytes(encode_json({'manifest_sha256':digest(raw)}))
        with self.assertRaises((ContractError,WorkspaceError)):
            self.service.restore(backup,destination='runtime/restores/unsafe')
        self.assertFalse((self.root/'runtime/restores/unsafe').exists())

    def test_partial_copy_failure_preserved_and_not_valid_backup(self):
        with patch('stock_video_studio.backup._copy',side_effect=OSError('synthetic interruption')):
            with self.assertRaises(OSError):self.create(backup_id='partial')
        self.assertTrue((self.root/'runtime/backups/partial/ATTEMPT.json').exists())
        self.assertFalse((self.root/'runtime/backups/partial/COMPLETE.json').exists())
        with self.assertRaises(FileNotFoundError):self.service.verify('runtime/backups/partial')
        with self.assertRaises(ContractError):self.create(backup_id='partial')

    def test_symlink_rejected(self):
        (self.root/'assets').mkdir()
        try:(self.root/'assets/linked').symlink_to(self.root/'README.md')
        except (OSError,NotImplementedError) as error:self.skipTest('Symlink creation unavailable: '+str(error))
        with self.assertRaises(WorkspaceError):self.create()

    def test_unresolved_lfs_pointer_rejected(self):
        self.ws.create_bytes('assets/pointer.bin',b'version https://git-lfs.github.com/spec/v1\noid sha256:123\nsize 10\n')
        with self.assertRaises(ContractError):self.create()

    def test_registered_missing_or_changed_artifact_rejected(self):
        self.base.register();intent=self.base.intent();self.repo.write_artifact(intent,b'original')
        row=self.repo._intent(intent);(self.root/row['path']).write_bytes(b'changed')
        with self.assertRaises(ContractError):self.create()

    def test_source_change_during_capture_rejected(self):
        called=[False]
        def mutate(*args):
            result=_copy(*args)
            if not called[0]:
                called[0]=True;(self.root/'AGENTS.md').write_bytes(b'changed during backup')
            return result
        with patch('stock_video_studio.backup._copy',side_effect=mutate):
            with self.assertRaises(ContractError):self.create()

    def test_saved_catalog_not_live_catalog_used_for_verification(self):
        self.base.register();backup=self.create()
        (self.root/'catalog/catalog-v001.json').write_bytes(b'live corruption')
        self.assertIsNotNone(self.service.verify(backup))
        self.service.restore(backup,destination='runtime/restores/catalog')

    def test_sqlite_wal_snapshot_reopens_without_sidecar_copy(self):
        self.repo.db.execute('PRAGMA journal_mode=WAL')
        self.base.register();backup=self.create();manifest=self.service.verify(backup)
        self.assertFalse(any(f['path'].endswith(('-wal','-shm')) for f in manifest['files']))
        restored=self.service.restore(backup,destination='runtime/restores/wal')
        with Repository(Workspace(self.root/restored),read_only=True) as repo:
            self.assertEqual(repo.snapshot(self.base.model.project.id),self.base.model)

    def test_verification_does_not_create_sidecars_or_change_snapshot(self):
        self.repo.db.execute('PRAGMA journal_mode=WAL')
        self.base.register();backup=self.create()
        path=self.root/backup
        before={str(p.relative_to(path)):digest(p.read_bytes()) for p in path.rglob('*') if p.is_file()}
        self.service.verify(backup)
        after={str(p.relative_to(path)):digest(p.read_bytes()) for p in path.rglob('*') if p.is_file()}
        self.assertEqual(after,before)

    def test_partial_restore_preserved_and_not_reported_complete(self):
        backup=self.create()
        with patch('stock_video_studio.backup._copy',side_effect=OSError('interrupted restore')):
            with self.assertRaises(OSError):self.service.restore(backup,destination='runtime/restores/partial')
        self.assertTrue((self.root/'runtime/restores/partial').is_dir())
        self.assertFalse((self.root/'runtime/restores/partial/runtime/restore-review.json').exists())
        with self.assertRaises(ContractError):self.service.restore(backup,destination='runtime/restores/partial')
        self.service.verify(backup)

    def test_restore_only_into_new_contained_recovery_workspace(self):
        backup=self.create()
        for destination in ('projects/recovery','../outside','runtime/restores/../escape','/external'):
            with self.assertRaises((ContractError,WorkspaceError)):
                self.service.restore(backup,destination=destination)
        self.assertFalse((self.root/'projects/recovery').exists())

    def test_git_history_bundle_recoverable_and_no_remote(self):
        def git(*args):
            result=subprocess.run(['git','-C',str(self.root),*args],capture_output=True,text=True,check=True)
            return result.stdout.strip()
        git('init','-b','main');git('add','README.md','AGENTS.md','.python-version')
        git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-m','fixture')
        head=git('rev-parse','HEAD');backup=self.create();manifest=self.service.verify(backup)
        self.assertEqual(manifest['git']['head'],head)
        restored=self.service.restore(backup,destination='runtime/restores/git')
        bundle=self.root/restored/'runtime/restore-information/git-history.bundle'
        result=subprocess.run(['git','bundle','verify',str(bundle)],cwd=self.root,capture_output=True)
        self.assertEqual(result.returncode,0)
        result=subprocess.run(['git','bundle','list-heads',str(bundle)],capture_output=True,text=True,check=True)
        self.assertIn(head,result.stdout);self.assertEqual(git('remote'),'')
        self.assertFalse((self.root/restored/'.git').exists())

    def test_v2_interrupted_and_metadata_approval_evidence_restored(self):
        base=workflow_fixtures.WorkflowTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        render,_,_=base.render_ready();out=base.complete(render)
        metadata=base.flow.enqueue(base.model.project.id,stage='metadata',scope_id=base.model.presentations[0].id,
            inputs={'video':base.bound(out['video'])},dependencies=[render],versions={'metadata':'fixture'})
        meta=base.complete(metadata)
        prepare=base.flow.enqueue(base.model.project.id,stage='prepare',scope_id=base.model.outputs[0].id,
            inputs={'video':base.bound(out['video']),'metadata':base.bound(meta['metadata'])},dependencies=[render,metadata],versions={'package':'fixture'})
        base.approve(prepare,gate='metadata')
        claim=base.flow.claim('fixture',process_identity='fixture-process',lease_seconds=10)
        base.time[0]+=11;base.flow.recover_expired(prepare,probe=lambda identity:'dead')
        service=BackupService(base.ws);backup=service.create(quiesced=True)
        restored=service.restore(backup,destination='runtime/restores/workflow')
        with Repository(Workspace(base.root/restored),read_only=True) as repo:
            flow=Workflow(repo)
            self.assertEqual(flow.job(prepare)['status'],'interrupted')
            self.assertTrue(flow._approved(flow.job(prepare),'metadata'))
            self.assertEqual(repo.history(),base.repo.history())
            self.assertEqual(flow.job(prepare)['attempt'],claim['attempt'])

    def test_running_cancel_pending_and_changed_workflow_input_block_backup(self):
        base=workflow_fixtures.WorkflowTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        job=base.scene();claim=base.flow.claim('worker',process_identity='fixture')
        service=BackupService(base.ws)
        with self.assertRaises(ContractError):service.create(quiesced=True)
        base.flow.cancel(job,actor='human',reason='stop')
        with self.assertRaises(ContractError):service.create(quiesced=True)
        base.flow.acknowledge_cancel(job,claim['claim_token'])
        binding=decode_json(base.flow.job(job)['specification'])['inputs']['concept']
        (base.root/binding['path']).write_bytes(b'changed input')
        with self.assertRaises(ContractError):service.create(quiesced=True)
