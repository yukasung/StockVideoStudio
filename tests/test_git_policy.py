"""Ignore-policy probes and actual index checks in isolated repositories."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import test_repository as fixtures
from stock_video_studio.git_policy import audit, LARGE_BYTES


class GitPolicyTests(unittest.TestCase):
    def setUp(self):
        base=fixtures.RepositoryTests(methodName='runTest');base.setUp();self.addCleanup(base.doCleanups)
        self.ws=base.ws;self.root=base.root
        self.ws.create_bytes('.gitignore',(ROOT/'.gitignore').read_bytes())
        self.git('init','-b','main')
        self.git('add','README.md','AGENTS.md','.python-version')

    def git(self,*args):
        return subprocess.run(['git','-C',str(self.root),*args],capture_output=True,check=True)

    def test_required_exclusions_and_trackable_components(self):
        result=audit(self.ws)
        self.assertTrue(result['passed'],result)
        self.assertEqual(result['tracked_files'],3)

    def test_force_tracked_secret_production_and_large_binary_flagged(self):
        for name in ('projects/original.blend','config/local.json','assets/large.bin'):
            self.ws.create_bytes(name,b'synthetic')
        with (self.root/'assets/large.bin').open('ab') as out:out.truncate(LARGE_BYTES+1)
        self.git('add','-f','projects/original.blend','config/local.json','assets/large.bin')
        result=audit(self.ws)
        self.assertFalse(result['passed']);self.assertEqual(len(result['findings']),3)
        self.assertEqual((self.root/'projects/original.blend').read_bytes(),b'synthetic')

    def test_missing_ignore_rule_detected(self):
        (self.root/'.gitignore').write_text('# fixture missing policy\n')
        result=audit(self.ws)
        self.assertFalse(result['passed']);self.assertIn('runtime/probe.txt',result['missing_exclusions'])

    def test_overbroad_ignore_catches_source_and_skills(self):
        with (self.root/'.gitignore').open('a') as out:out.write('\n/src/\n/.agents/\n')
        result=audit(self.ws)
        self.assertFalse(result['passed']);self.assertIn('src/probe.py',result['blocked_tracking'])
