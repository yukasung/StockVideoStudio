"""Scene operator surface; public routes use real guarded services."""
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import test_scenes as fixtures
from stock_video_studio.cli import main
from stock_video_studio.configuration import encode_json


class SceneCliTests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.SceneTests(methodName='runTest');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.root=self.base.root;self.ws=self.base.ws
    def call(self,*args):
        out=StringIO();err=StringIO()
        with redirect_stdout(out),redirect_stderr(err):code=main(['--workspace',str(self.root),*args])
        raw=out.getvalue()+err.getvalue();return code,json.loads(raw),raw
    def document(self,value):
        path='runtime/scene-cli/'+uuid4().hex+'.json';self.ws.create_bytes(path,encode_json(value));return path
    def test_readiness_no_install_no_implicit_database_or_scene(self):
        before=set(self.root.rglob('*'))
        with patch('stock_video_studio.scenes.shutil.which',return_value=None):code,result,_=self.call('blender','readiness')
        self.assertEqual(code,0);self.assertFalse(result['result']['phase_3_accepted'])
        self.assertEqual(set(self.root.rglob('*')),before)
        code,result,raw=self.call('blender','probe','--executable',str(self.root/'private-missing-blender'))
        self.assertEqual(code,1);self.assertNotIn('private-missing-blender',raw)
    def test_template_import_inspection_binding_and_immutable_promotion(self):
        source,inventory=self.base.source()
        code,result,_=self.call('template','import','--source-root',source,'--inventory',self.document(inventory))
        self.assertEqual(code,0,result);intake=result['result']['intake'];self.assertFalse(result['result']['verified'])
        with patch('stock_video_studio.cli.BlenderRunner',return_value=self.base.runner):
            code,result,_=self.call('template','inventory',intake,'--capability',self.base.capability)
            self.assertEqual(code,0,result);self.assertFalse(result['result']['verified'])
            code,result,_=self.call('template','inspect',intake,'--definition',self.document(fixtures.template_definition()),'--capability',self.base.capability)
            self.assertEqual(code,0,result);review=result['result']['review']
            code,result,_=self.call('template','binding',review);self.assertEqual(code,0);bound=result['result']['binding']
            code,result,_=self.call('template','promote',review,'--actor','synthetic human','--reason','fixture approval','--binding',bound)
            self.assertEqual(code,0,result);self.assertTrue((self.root/result['result']['manifest']).is_file())
    def test_scene_plan_review_allocate_build_routes(self):
        plan,_,_=self.base.plan('procedural-orbit',approved=False)
        with patch('stock_video_studio.cli.BlenderRunner',return_value=self.base.runner):
            code,result,_=self.call('scene-plan','binding',plan);self.assertEqual(code,0);bound=result['result']['binding']
            code,result,_=self.call('scene-plan','approve',plan,'--actor','synthetic human','--reason','fixture review','--binding',bound)
            self.assertEqual(code,0,result);approval=result['result']['approval']
            code,result,_=self.call('scene-plan','allocate',plan,'--approval',approval,'--slug','cli-fixture')
            self.assertEqual(code,0,result);job=result['result']['job_id'];self.assertFalse(result['result']['scene_created'])
            code,result,_=self.call('scene','build',job)
            self.assertEqual(code,0,result);self.assertEqual(result['result']['visual_review'],'pending-phase-4')
