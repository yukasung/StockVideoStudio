"""CLI routes share services; fixture approvals never apply to actual media."""
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import test_previews as fixtures
from stock_video_studio.cli import main
from stock_video_studio.configuration import encode_json
from stock_video_studio.previews import HUMAN_FLAGS


class PreviewCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.PreviewTests.setUpClass()
        cls.addClassCleanup(fixtures.PreviewTests.doClassCleanups)
    def setUp(self):
        base=fixtures.PreviewTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        self.base=base;self.root=base.root;self.ws=base.ws
    def call(self,*args):
        out=StringIO();err=StringIO()
        with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.root),*args])
        return code,json.loads(out.getvalue()+err.getvalue()),out.getvalue()+err.getvalue()
    def document(self,value):
        path='runtime/preview-cli/'+uuid4().hex+'.json';self.ws.create_bytes(path,encode_json(value));return path
    def test_readiness_and_inspect_pending_do_not_create_files(self):
        before=set(self.root.rglob('*'))
        with patch('stock_video_studio.cli.shutil.which',return_value=None):code,result,_=self.call('preview','readiness')
        self.assertEqual(code,0);self.assertFalse(result['result']['actual_preview_accepted'])
        code,result,_=self.call('preview','inspect',self.base.job)
        self.assertEqual(code,1);self.assertEqual(set(self.root.rglob('*')),before)
    def test_publish_inspect_review_and_readonly_status(self):
        manifest=self.document(self.base.manifest())
        with patch('stock_video_studio.cli.FFmpegInspector',return_value=self.base.inspector):code,result,_=self.call('preview','publish',self.base.job,'--manifest',manifest)
        self.assertEqual(code,0,result);self.assertFalse(result['result']['approved'])
        code,result,_=self.call('preview','inspect',self.base.job);self.assertEqual(code,0,result)
        packet=result['result'];value={'actor':'synthetic human','decision':'approved','reason':'fixture only','binding':packet['binding'],
            'checklist':{**{k:True for k in HUMAN_FLAGS},'repeat_cycles':3},'exceptions':[]}
        code,result,_=self.call('preview','review',self.base.job,'--file',self.document(value));self.assertEqual(code,0,result)
        before=set(self.root.rglob('*'));code,result,_=self.call('preview','status',self.base.job)
        self.assertEqual(code,0);self.assertTrue(result['result']['approved']);self.assertEqual(set(self.root.rglob('*')),before)
    def test_profile_binding_and_missing_database_do_not_initialize(self):
        approved=json.loads(self.ws.read_bytes(self.base.profile));proposal=approved['proposal']['path']
        code,result,_=self.call('preview','profile','binding',proposal);self.assertEqual(code,0)
        code,result,raw=self.call('--database','runtime/private-absent.sqlite3','preview','status',self.base.job)
        self.assertEqual(code,1);self.assertNotIn('private-absent',raw);self.assertFalse((self.root/'runtime/private-absent.sqlite3').exists())
