"""Operator routes use the same guards; no fixture mode exposed in CLI."""
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import test_renders as fixtures
from stock_video_studio.cli import main
from stock_video_studio.configuration import encode_json
from stock_video_studio.renders import REVIEW_FLAGS


class RenderCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):fixtures.RenderTests.setUpClass();cls.addClassCleanup(fixtures.RenderTests.doClassCleanups)
    def setUp(self):
        self.base=fixtures.RenderTests(methodName='runTest');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.ws=self.base.ws
    def call(self,*args):
        out=StringIO();err=StringIO()
        with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.ws.root),*args])
        return code,json.loads(out.getvalue()+err.getvalue())
    def document(self,value):
        path='runtime/delivery-cli/'+uuid4().hex+'.json';self.ws.create_bytes(path,encode_json(value));return path
    def test_readiness_missing_database_and_no_fixture_option(self):
        before=set(self.ws.root.rglob('*'))
        code,result=self.call('render','readiness');self.assertEqual(code,0);self.assertFalse(result['result']['actual_outputs_accepted'])
        code,_=self.call('--database','runtime/absent.sqlite3','render','inventory',self.base.sample)
        self.assertEqual(code,1);self.assertFalse(self.ws.path('runtime/absent.sqlite3').exists())
        code,_=self.call('render','run',self.base.sample,'--fixture');self.assertEqual(code,2)
        self.assertEqual(set(self.ws.root.rglob('*')),before)
    def test_cli_sample_budget_render_and_human_review(self):
        with patch('stock_video_studio.cli.DeliveryBackend',return_value=self.base.backend):
            code,result=self.call('render','run',self.base.sample);self.assertEqual(code,0,result)
        code,result=self.call('render','request',self.base.sample,'--seconds','600','--bytes',str(32*1024*1024));self.assertEqual(code,0,result);job=result['result']['job_id']
        code,result=self.call('render','authorization',job);self.assertEqual(code,0,result)
        packet=result['result'];receipt=self.document({'actor':'synthetic human','reason':'fixtures only','binding':packet['binding']})
        code,result=self.call('render','authorize',job,'--file',receipt);self.assertEqual(code,0,result)
        with patch('stock_video_studio.cli.DeliveryBackend',return_value=self.base.backend):
            code,result=self.call('render','run',job);self.assertEqual(code,0,result);self.assertFalse(result['result']['approved'])
        code,result=self.call('render','inspect',job);self.assertEqual(code,0,result)
        receipt=self.document({'actor':'synthetic human','reason':'fixtures only','binding':result['result']['binding'],'decision':'approved',
            'checklist':{**{k:True for k in REVIEW_FLAGS},'repeat_cycles':3}})
        code,result=self.call('render','review',job,'--file',receipt);self.assertEqual(code,0,result)
        code,result=self.call('render','convert-request',job);self.assertEqual(code,0,result)
