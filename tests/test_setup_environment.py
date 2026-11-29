"""Setup guards only; preserve isolated fixtures inside ignored runtime/."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('setup_environment', ROOT / 'scripts/setup_environment.py')
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.root = ROOT / 'runtime/setup-tests' / str(uuid.uuid4())
        self.root.mkdir(parents=True)
        (self.root / '.python-version').write_text('3.12.15\n')

    def test_check_does_not_create_environment(self):
        setup.inspect(self.root)
        self.assertFalse((self.root / '.venv').exists())

    def test_wrong_version_cannot_create_environment(self):
        with patch.object(setup.platform, 'python_version', return_value='3.9.6'):
            with self.assertRaises(ValueError):
                setup.create_environment(self.root)
        self.assertFalse((self.root / '.venv').exists())

    def test_existing_directory_preserved(self):
        target = self.root / '.venv'
        target.mkdir()
        marker = target / 'original.txt'
        marker.write_text('preserve me')
        with patch.object(setup.platform, 'python_version', return_value='3.12.15'):
            with self.assertRaises(FileExistsError):
                setup.create_environment(self.root)
        self.assertEqual(marker.read_text(), 'preserve me')

    def test_occupied_file_preserved(self):
        target = self.root / '.venv'
        target.write_text('original')
        with patch.object(setup.platform, 'python_version', return_value='3.12.15'):
            with self.assertRaises(FileExistsError):
                setup.create_environment(self.root)
        self.assertEqual(target.read_text(), 'original')

    def test_failed_creation_preserves_partial_output(self):
        with patch.object(setup.platform, 'python_version', return_value='3.12.15'), \
                patch.object(setup.venv.EnvBuilder, 'create', side_effect=RuntimeError('failed')):
            with self.assertRaises(RuntimeError):
                setup.create_environment(self.root)
        self.assertTrue((self.root / '.venv').is_dir())

    @unittest.skipUnless(sys.version_info[:3] == (3, 12, 15), 'requires selected interpreter')
    def test_real_environment_uses_selected_version(self):
        import subprocess
        exe = setup.create_environment(self.root)
        result = subprocess.run([exe, '-B', '-c', 'import sys; print(sys.version.split()[0])'],
                                text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.strip(), '3.12.15')
        self.assertFalse((self.root / '.venv/lib/python3.12/site-packages/pip').exists())


if __name__ == '__main__':
    unittest.main()
