"""Foundation operator routes reuse services and preserve guards/state."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_repository as repository_fixtures
from stock_video_studio.cli import main
from stock_video_studio.repository import Repository
from stock_video_studio.workflow import Workflow
from stock_video_studio.configuration import encode_json


class CliTests(unittest.TestCase):
    def setUp(self):
        self.base=repository_fixtures.RepositoryTests(methodName='runTest');self.base.setUp()
        self.addCleanup(self.base.doCleanups)
        self.repo=self.base.repo;self.ws=self.base.ws;self.root=self.base.root
        for name in ('config/defaults.json','catalog/keywords/seed-v001.json'):
            self.ws.create_bytes(name,(ROOT/name).read_bytes())

    def run_cli(self,*args):
        output=StringIO();errors=StringIO()
        with redirect_stdout(output),redirect_stderr(errors):
            code=main(['--workspace',str(self.root),*args])
        raw=output.getvalue() if code==0 else errors.getvalue()
        return code,json.loads(raw),output.getvalue()+errors.getvalue()

    def job(self,claim=False):
        _,_,_,bindings=self.base.register()
        Workflow.install(self.repo,quiesced=True)
        flow=Workflow(self.repo)
        job=flow.enqueue(self.base.model.project.id,stage='scene',scope_id=self.base.model.revision.id,
                         inputs=bindings,versions={'python':'3.12.15'})
        if claim:
            for gate in ('reference','plan'):
                flow.decide(job,gate=gate,actor='test human',decision='approved',reason='fixture',
                            confirmed_binding=flow.review_binding(job,gate))
            return flow,job,flow.claim('worker',process_identity='private-process-identity')
        return flow,job,None

    def test_backup_create_verify_restore_routes_no_automatic_resume(self):
        code,value,_=self.run_cli('backup','create','--quiesced','--id','cli-test')
        self.assertEqual(code,0,value)
        path=value['result']['snapshot']
        code,value,_=self.run_cli('backup','verify',path)
        self.assertEqual(code,0,value);self.assertTrue(value['result']['verified'])
        code,value,_=self.run_cli('backup','restore',path,'--destination','runtime/restores/cli-test')
        self.assertEqual(code,0,value);self.assertFalse(value['result']['jobs_resumed'])
        code,value,_=self.run_cli('backup','restore',path,'--destination','runtime/restores/cli-test')
        self.assertEqual(code,1)

    def test_backup_explicit_quiescence_and_source_only_routes(self):
        code,value,_=self.run_cli('backup','create')
        self.assertEqual(code,1)
        code,value,_=self.run_cli('--database','runtime/absent.sqlite3','backup','create','--quiesced','--source-only')
        self.assertEqual(code,0,value);self.assertTrue(value['result']['source_only'])
        self.assertFalse((self.root/'runtime/absent.sqlite3').exists())

    def test_backup_errors_do_not_expose_input_data(self):
        code,value,raw=self.run_cli('backup','verify','runtime/backups/private-secret')
        self.assertEqual(code,1);self.assertNotIn('private-secret',raw)

    def test_doctor_readonly_and_missing_media_tools_do_not_block_foundation(self):
        before=set(self.root.rglob('*'))
        with patch('stock_video_studio.environment.shutil.which',return_value=None):
            code,value,_=self.run_cli('doctor')
        self.assertEqual(code,0)
        self.assertTrue(value['result']['foundation_ready'])
        self.assertFalse(value['result']['production_ready'])
        self.assertEqual(len(value['result']['later_stage_missing']),3)
        self.assertEqual(set(self.root.rglob('*')),before)

    def test_doctor_fails_wrong_python_without_installing(self):
        with patch('stock_video_studio.environment.platform.python_version',return_value='3.9.6'):
            out=StringIO();err=StringIO()
            with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.root),'doctor'])
        self.assertEqual(code,1)
        self.assertFalse(json.loads(out.getvalue())['result']['python_matches'])

    def test_config_validate_and_catalog_list_reuse_services(self):
        code,value,_=self.run_cli('config','validate')
        self.assertEqual(code,0);self.assertTrue(value['result']['valid'])
        code,value,_=self.run_cli('catalog','list','--dimension','categories')
        self.assertEqual(code,0)
        self.assertEqual(len(value['result']['dimensions']['categories']),19)
        self.assertTrue(all(e['status']=='draft' for e in value['result']['dimensions']['categories']))

    def test_local_config_values_not_echoed_and_configured_tools_not_launched(self):
        executable=self.root/'fake-blender'
        executable.write_text('this is not an executable')
        self.ws.create_bytes('config/local.json',encode_json({'executables':{'blender':str(executable)}}))
        code,value,raw=self.run_cli('config','validate','--local','config/local.json')
        self.assertEqual(code,0);self.assertNotIn(str(executable),raw)
        with patch('subprocess.run',side_effect=AssertionError('must not launch tool')):
            code,value,_=self.run_cli('doctor','--local','config/local.json')
        self.assertEqual(code,0);self.assertEqual(value['result']['tool_paths']['blender'],str(executable))

    def test_status_missing_db_never_initializes_and_rejects_escape(self):
        code,value,_=self.run_cli('--database','runtime/missing.sqlite3','status')
        self.assertEqual(code,0);self.assertFalse(value['result']['initialized'])
        self.assertFalse((self.root/'runtime/missing.sqlite3').exists())
        for target in ('../outside.sqlite3','config/missing.sqlite3'):
            code,_,_=self.run_cli('--database',target,'status');self.assertEqual(code,1)

    def test_read_only_repository_refuses_writes(self):
        with Repository(self.ws,read_only=True) as readonly:
            with self.assertRaises(sqlite3.OperationalError):readonly.create_request('not allowed')
        self.assertEqual(self.repo.summary()['request_count'],0)

    def test_status_and_history_query_committed_rows_without_payload_leaks(self):
        flow,job,claim=self.job(claim=True)
        code,value,_=self.run_cli('status','--project',self.base.model.project.id)
        self.assertEqual(code,0);self.assertEqual(value['result']['snapshot']['revision']['id'],self.base.model.revision.id)
        code,value,raw=self.run_cli('history','--project',self.base.model.project.id,'--limit','2')
        self.assertEqual(code,0);self.assertEqual(len(value['result']['events']),2)
        self.assertNotIn(claim['claim_token'],raw)
        self.assertNotIn('private-process-identity',raw)
        self.assertTrue(all('payload' not in e for e in value['result']['events']))

    def test_init_absent_only_and_no_implicit_workflow_upgrade(self):
        code,value,_=self.run_cli('--database','runtime/created.sqlite3','init')
        self.assertEqual(code,0);self.assertEqual(value['result']['schema_version'],1)
        original=(self.root/'runtime/created.sqlite3').read_bytes()
        code,_,_=self.run_cli('--database','runtime/created.sqlite3','init')
        self.assertEqual(code,1);self.assertEqual((self.root/'runtime/created.sqlite3').read_bytes(),original)
        code,_,_=self.run_cli('--database','runtime/blocked.sqlite3','init','--workflow')
        self.assertEqual(code,1);self.assertFalse((self.root/'runtime/blocked.sqlite3').exists())

    def test_explicit_workflow_init_and_migration_with_backup(self):
        code,value,_=self.run_cli('--database','runtime/new-workflow.sqlite3','init','--workflow','--quiesced')
        self.assertEqual(code,0);self.assertEqual(value['result']['schema_version'],2)
        self.assertTrue((self.root/value['result']['migration_backup']).exists())
        code,_,_=self.run_cli('workflow','migrate');self.assertEqual(code,1)
        self.assertEqual(self.repo.db.execute('PRAGMA user_version').fetchone()[0],1)
        code,value,_=self.run_cli('workflow','migrate','--quiesced')
        self.assertEqual(code,0);self.assertTrue((self.root/value['result']['migration_backup']).exists())

    def test_cancel_resume_routes_enforce_running_ack_guard(self):
        flow,job,claim=self.job(claim=True)
        code,value,raw=self.run_cli('jobs','show',job)
        self.assertEqual(code,0);self.assertNotIn(claim['claim_token'],raw)
        code,value,_=self.run_cli('jobs','cancel',job,'--actor','human','--reason','stop')
        self.assertEqual(code,0);self.assertEqual(value['result']['status'],'running')
        code,_,_=self.run_cli('jobs','resume',job,'--actor','human');self.assertEqual(code,1)
        flow.acknowledge_cancel(job,claim['claim_token'])
        code,value,_=self.run_cli('jobs','resume',job,'--actor','human')
        self.assertEqual(code,0);self.assertEqual(value['result']['status'],'queued')

    def test_manifest_commands_reuse_unknown_file_guard(self):
        self.base.register();project=self.base.model.project.id
        code,value,_=self.run_cli('manifest','status',project)
        self.assertEqual(code,0);self.assertEqual(value['result']['status'],'missing')
        code,value,_=self.run_cli('manifest','publish',project)
        self.assertEqual(code,0);path=self.root/value['result']['path']
        path.write_bytes(b'operator edit')
        code,_,_=self.run_cli('manifest','publish',project)
        self.assertEqual(code,1);self.assertEqual(path.read_bytes(),b'operator edit')

    def test_redacted_errors_no_traceback_no_unsupported_execution(self):
        for args in [('render','sentinel-secret'),('upload',),('jobs','show','sentinel-secret'),
                     ('history','--limit','101'),('config','validate','--local','../outside.json')]:
            code,value,raw=self.run_cli(*args)
            self.assertNotEqual(code,0);self.assertFalse(value['ok'])
            self.assertNotIn('sentinel-secret',raw);self.assertNotIn('Traceback',raw)
        with patch('stock_video_studio.cli.load_config',side_effect=OSError('private-secret-value')):
            code,_,raw=self.run_cli('config','validate')
        self.assertEqual(code,1);self.assertNotIn('private-secret-value',raw)

    def test_bootstrap_rejects_wrong_python_before_app_dispatch(self):
        from stock_video_studio.bootstrap import launch
        output=StringIO();errors=StringIO()
        with patch('stock_video_studio.bootstrap.platform.python_version',return_value='3.9.6'), \
             patch('stock_video_studio.cli.main',side_effect=AssertionError('must not dispatch')), \
             redirect_stdout(output),redirect_stderr(errors):
            code=launch(['doctor'])
        self.assertEqual(code,1)
        self.assertEqual(json.loads(errors.getvalue())['error']['code'],'interpreter')
        self.assertNotIn('Traceback',errors.getvalue())

    def test_source_launcher_works_outside_checkout_without_installation(self):
        result=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/studio.py'),'--workspace',str(self.root),
                               'config','validate'],cwd=self.root.parent,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['result']['valid'])


if __name__=='__main__':unittest.main()
