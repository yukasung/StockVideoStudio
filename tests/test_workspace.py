"""Behavioral workspace tests; fixtures are retained inside ignored runtime/."""
import hashlib
import os
from pathlib import Path
import shutil
import sys
import threading
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from stock_video_studio.workspace import Workspace, WorkspaceError, WorkspaceBusyError


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.area = ROOT / 'runtime/workspace-tests' / uuid.uuid4().hex
        self.root = self.area / 'workspace'
        self.root.mkdir(parents=True)
        (self.root / 'README.md').write_text('# StockVideoStudio\n')
        (self.root / 'AGENTS.md').write_text('fixture')
        (self.root / '.python-version').write_text('3.12.15\n')
        self.ws = Workspace(self.root)

    def test_discover_from_nested_directory_and_file(self):
        nested = self.root / 'nested'
        nested.mkdir()
        file = nested / 'note.txt'
        file.write_text('fixture')
        self.assertEqual(Workspace.discover(nested).root, self.root)
        self.assertEqual(Workspace.discover(file).root, self.root)

    def test_invalid_root(self):
        with self.assertRaises(WorkspaceError):
            Workspace(self.area)

    def test_readonly_resolution_creates_nothing(self):
        path = self.ws.path('projects/202611/example/scene.blend')
        self.assertFalse(path.exists())
        self.assertFalse((self.root / 'projects').exists())

    def test_portable_path_rejections(self):
        invalid = ['', '/tmp/file', '../file', 'x/../file', 'x/./file', 'x//file',
                   'C:/file', 'C:relative', '//server/share', '\\\\server\\share',
                   'x\\file', 'NUL.txt', 'com1', 'LPT¹.txt', 'x/name.', 'name ',
                   'x/a:b', 'a?b', 'x/line\nfeed', '.git/config', '.workspace-write.lock']
        for relative in invalid:
            with self.subTest(relative=relative), self.assertRaises(WorkspaceError):
                self.ws.create_text(relative, 'bad')
        self.assertFalse((self.area / 'file').exists())
        self.assertFalse((self.root / 'projects').exists())

    def test_existing_artifact_preserved_for_all_media_types(self):
        for name in ['scene.blend', 'reference.png', 'preview.mp4', 'final.mp4']:
            relative = 'projects/202611/job/' + name
            original = self.ws.create_bytes(relative, b'original bytes')
            before = hashlib.sha256(original.read_bytes()).hexdigest()
            with self.assertRaises(FileExistsError):
                self.ws.create_bytes(relative, b'replacement')
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), before)

    def test_case_and_unicode_collisions(self):
        self.ws.create_text('assets/Camera.txt', 'original')
        self.ws.create_text('assets/caf\u00e9.txt', 'original')
        for relative in ['assets/camera.txt', 'ASSETS/new.txt', 'assets/cafe\u0301.txt']:
            with self.subTest(relative=relative), self.assertRaises(WorkspaceError):
                self.ws.create_text(relative, 'bad')

    def test_master_tree_is_readonly_even_for_new_files(self):
        master = self.root / 'templates/blender/v001/master.blend'
        master.parent.mkdir(parents=True)
        master.write_bytes(b'master')
        for relative in ['templates/blender/v001/master.blend', 'templates/blender/v002/master.blend']:
            with self.assertRaises(WorkspaceError):
                self.ws.create_bytes(relative, b'bad')
        self.assertEqual(master.read_bytes(), b'master')
        self.assertFalse((master.parent.parent / 'v002').exists())

    def test_symlink_escape_internal_and_dangling_rejected(self):
        outside = self.area / 'outside'
        outside.mkdir()
        for name, target in [('escape', outside), ('internal', self.root / 'README.md'),
                             ('dangling', outside / 'missing')]:
            link = self.root / name
            try:
                link.symlink_to(target, target_is_directory=target.is_dir())
            except (OSError, NotImplementedError) as error:
                self.skipTest('Symlink creation unavailable: ' + str(error))
            with self.assertRaises(WorkspaceError):
                self.ws.create_text(name + '/bad.txt' if name == 'escape' else name, 'bad')
            with self.assertRaises(WorkspaceError):
                self.ws.read_bytes(name)
        self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipUnless(os.name == 'nt', 'real junction check requires Windows')
    def test_windows_junction_escape_rejected(self):
        import subprocess
        outside = self.area / 'junction-target'
        outside.mkdir()
        junction = self.root / 'junction'
        result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(junction), str(outside)],
                                capture_output=True, text=True)
        if result.returncode:
            self.skipTest('Junction creation unavailable on this Windows host')
        with self.assertRaises(WorkspaceError):
            self.ws.create_text('junction/escaped.txt', 'bad')
        self.assertFalse((outside / 'escaped.txt').exists())

    def test_reparse_point_detection(self):
        from stock_video_studio.workspace import _linked
        from types import SimpleNamespace
        fake = SimpleNamespace(lstat=lambda: SimpleNamespace(st_mode=0o040755, st_file_attributes=0x400))
        self.assertTrue(_linked(fake))

    def test_occupied_parent_does_not_change_original(self):
        self.ws.create_text('assets', 'occupied')
        with self.assertRaises(WorkspaceError):
            self.ws.create_text('assets/new.txt', 'bad')
        self.assertEqual(self.ws.read_bytes('assets'), b'occupied')

    def test_relocation_by_copy_preserves_relative_paths(self):
        self.ws.create_text('projects/202611/job/concept.md', 'portable')
        destination = self.area / 'different-location'
        shutil.copytree(self.root, destination)
        moved = Workspace.discover(destination / 'projects')
        self.assertEqual(moved.read_bytes('projects/202611/job/concept.md'), b'portable')
        moved.create_text('projects/202611/job/new.txt', 'new machine')
        self.assertFalse((self.root / 'projects/202611/job/new.txt').exists())

    def test_existing_lock_is_preserved(self):
        lock = self.root / '.workspace-write.lock'
        lock.write_text('interrupted writer')
        with self.assertRaises(WorkspaceBusyError):
            self.ws.create_text('artifact.txt', 'bad')
        self.assertEqual(lock.read_text(), 'interrupted writer')
        self.assertFalse((self.root / 'artifact.txt').exists())

    def test_concurrent_writer_rejected_without_overwriting(self):
        errors = []
        def contender():
            try:
                self.ws.create_text('artifact.txt', 'contender')
            except WorkspaceBusyError:
                errors.append('busy')
        with self.ws._writer():
            thread = threading.Thread(target=contender)
            thread.start()
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
        self.assertEqual(errors, ['busy'])
        self.ws.create_text('artifact.txt', 'winner')
        self.assertEqual(self.ws.read_bytes('artifact.txt'), b'winner')

    def test_projection_update_preserves_history(self):
        relative = 'projects/202611/job/project.json'
        self.ws.create_bytes(relative, b'{"revision":1}')
        history = self.ws.update_projection(relative, b'{"revision":2}',
                    expected_sha256=hashlib.sha256(b'{"revision":1}').hexdigest())
        self.assertEqual(history.read_bytes(), b'{"revision":1}')
        self.assertEqual(self.ws.read_bytes(relative), b'{"revision":2}')
        with self.assertRaises(FileExistsError):
            self.ws.create_bytes(history.relative_to(self.root).as_posix(), b'bad')

    def test_stale_projection_update_has_no_artifact_changes(self):
        relative = 'projects/202611/job/metadata.md'
        self.ws.create_text(relative, 'current')
        before = set(self.root.rglob('*'))
        with self.assertRaises(WorkspaceError):
            self.ws.update_projection(relative, b'bad', expected_sha256='stale')
        self.assertEqual(set(self.root.rglob('*')), before)
        self.assertEqual(self.ws.read_bytes(relative), b'current')

    def test_protected_files_cannot_use_projection_replacement(self):
        for relative in ['projects/202611/job/scene.blend', 'config/defaults.json',
                         'templates/blender/master.blend', 'AGENTS.md']:
            with self.assertRaises(WorkspaceError):
                self.ws.update_projection(relative, b'bad', expected_sha256='anything')

    def test_failed_projection_promotion_preserves_original_and_attempt(self):
        relative = 'projects/202611/job/metadata.md'
        self.ws.create_text(relative, 'old')
        with patch('stock_video_studio.workspace.os.replace', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                self.ws.update_projection(relative, b'new',
                    expected_sha256=hashlib.sha256(b'old').hexdigest())
        self.assertEqual(self.ws.read_bytes(relative), b'old')
        folder = self.root / 'projects/202611/job'
        self.assertEqual([p.read_bytes() for p in folder.glob('*.history-*')], [b'old'])
        self.assertEqual([p.read_bytes() for p in folder.glob('*.pending-*')], [b'new'])
        self.assertFalse((self.root / '.workspace-write.lock').exists())


if __name__ == '__main__':
    unittest.main()
