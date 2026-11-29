"""Operator handoff through shared intake services, without provider execution."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_intake as fixtures
from stock_video_studio.cli import main
from stock_video_studio.configuration import encode_json


class IntakeCliTests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.IntakeTests(methodName='runTest');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.ws=self.base.ws;self.root=self.base.root

    def call(self,*args):
        out=StringIO();err=StringIO()
        with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.root),*args])
        raw=out.getvalue()+err.getvalue();return code,json.loads(raw),raw

    def document(self,value):
        path='runtime/intake-cli/'+uuid4().hex+'.json';self.ws.create_bytes(path,encode_json(value));return path

    def test_end_to_end_cli_wait_import_review_and_readonly_show(self):
        code,result,_=self.call('request','create','--label','Synthetic CLI request')
        self.assertEqual(code,0);request=result['result']['request_id']
        code,result,_=self.call('concept','propose',request,'--file',self.document(fixtures.proposal()))
        self.assertEqual(code,0,result);concept=result['result']['concept_id']
        code,result,_=self.call('concept','binding',concept);self.assertEqual(code,0)
        code,result,_=self.call('reference','prompt',concept);self.assertEqual(code,0)
        prompt=result['result']['prompt_id']
        code,result,_=self.call('request','show',request)
        self.assertEqual(code,0);self.assertEqual(result['result']['state'],'awaiting_reference')
        self.ws.create_bytes('assets/cli-source.png',fixtures.png())
        code,result,_=self.call('reference','import',prompt,'--source','assets/cli-source.png','--provenance',self.document(fixtures.provenance()))
        self.assertEqual(code,0,result);candidate=result['result']['candidate_id'];self.assertFalse(result['result']['verified'])
        code,packet,_=self.call('reference','inspect',candidate)
        self.assertEqual(code,0,packet);self.assertTrue(packet['result']['human_review_required'])
        self.assertTrue((self.root/packet['result']['evidence']['path']).is_file())
        code,result,_=self.call('request','history',request,'--limit','5')
        self.assertEqual(code,0);self.assertEqual(len(result['result']['events']),3)
        code,result,_=self.call('reference','analyze',candidate,'--file',self.document(fixtures.analysis()))
        self.assertEqual(code,0,result)
        code,result,_=self.call('reference','binding',candidate);self.assertEqual(code,0)
        binding=result['result']['binding']
        code,result,_=self.call('reference','review',candidate,'--actor','fixture human','--reason','reviewed synthetic image',
                                '--decision','approved','--binding',binding)
        self.assertEqual(code,0,result);self.assertFalse(result['result']['production_allowed'])
        before=set(self.root.rglob('*'));code,result,_=self.call('request','show',request)
        self.assertEqual(code,0);self.assertEqual(result['result']['state'],'reference_verified')
        self.assertEqual(set(self.root.rglob('*')),before)
        self.assertFalse((self.root/'projects').exists())

    def test_explicit_cli_migration_existing_database_only(self):
        code,result,_=self.call('--database','runtime/cli.sqlite3','intake','migrate','--quiesced')
        self.assertEqual(code,1);self.assertFalse((self.root/'runtime/cli.sqlite3').exists())
        code,result,_=self.call('--database','runtime/cli.sqlite3','init','--workflow','--quiesced')
        self.assertEqual(code,0,result)
        code,result,_=self.call('--database','runtime/cli.sqlite3','intake','migrate')
        self.assertEqual(code,1)
        code,result,_=self.call('--database','runtime/cli.sqlite3','intake','migrate','--quiesced')
        self.assertEqual(code,0,result);self.assertEqual(result['result']['schema_version'],3)

    def test_stale_confirmation_and_input_paths_rejected_without_echo(self):
        _,_,candidate,_=self.base.candidate()
        code,result,raw=self.call('reference','review',candidate,'--actor','fixture human','--reason','test',
                                  '--decision','approved','--binding','private-input')
        self.assertEqual(code,1);self.assertNotIn('private-input',raw)
        code,result,raw=self.call('concept','propose',self.base.request,'--file','../private-input.json')
        self.assertEqual(code,1);self.assertNotIn('private-input',raw)

    def test_nonpng_import_reports_failed_checks_without_successful_verification(self):
        concept=self.base.propose();prompt=self.base.intake.save_prompt(concept)
        self.ws.create_bytes('assets/not-png.jpg',b'not a PNG')
        code,result,_=self.call('reference','import',prompt,'--source','assets/not-png.jpg','--provenance',self.document(fixtures.provenance()))
        self.assertEqual(code,0,result);self.assertFalse(result['result']['verified'])
        self.assertFalse(result['result']['properties']['technical_valid'])
