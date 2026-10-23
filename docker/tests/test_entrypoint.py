"""Source-only startup tests. Do not run the image or use real business data."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('docker_entrypoint', Path(__file__).resolve().parents[1] / 'entrypoint.py')
entrypoint = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(entrypoint)


class EntrypointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ('data', 'uploads', 'logs'):
            (self.root / name).mkdir()
        self.database = self.root / 'data/windows-classroom.db'
        self.database.write_bytes(b'existing database placeholder; never opened by the guard')
        self.manifest = self.root / 'data/.sqlite-bootstrap.json'
        self.manifest.write_text('{}', encoding='utf8')
        (self.root / 'index.html').write_text('frontend', encoding='utf8')
        self.env = {
            'LOCAL_DATA_DIR': str(self.root / 'data'),
            'LOCAL_DATABASE_PATH': str(self.database),
            'UPLOAD_DIR': str(self.root / 'uploads'),
            'LOG_DIR': str(self.root / 'logs'),
            'FRONTEND_INDEX_PATH': str(self.root / 'index.html'),
            'JWT_SECRET_KEY': 'test-only-persistent-key',
        }

    def test_valid_layout_does_not_modify_imported_files(self):
        before = self.database.read_bytes()
        entrypoint.validate_runtime(self.env)
        self.assertEqual(self.database.read_bytes(), before)
        self.assertEqual(self.manifest.read_text(), '{}')
        self.assertEqual(list((self.root / 'uploads').iterdir()), [])

    def test_missing_database_is_not_created(self):
        self.database.unlink()
        with self.assertRaisesRegex(RuntimeError, 'automatic seeding is disabled'):
            entrypoint.validate_runtime(self.env)
        self.assertFalse(self.database.exists())

    def test_missing_manifest_is_not_created(self):
        self.manifest.unlink()
        with self.assertRaisesRegex(RuntimeError, 'automatic seeding is disabled'):
            entrypoint.validate_runtime(self.env)
        self.assertFalse(self.manifest.exists())

    def test_missing_mount_is_not_created(self):
        missing = self.root / 'missing-uploads'
        self.env['UPLOAD_DIR'] = str(missing)
        with self.assertRaisesRegex(RuntimeError, 'mounted directory is missing'):
            entrypoint.validate_runtime(self.env)
        self.assertFalse(missing.exists())

    def test_permission_failure_is_actionable(self):
        with patch.object(entrypoint.tempfile, 'TemporaryFile', side_effect=PermissionError('denied')):
            with self.assertRaisesRegex(RuntimeError, '10001:10001'):
                entrypoint.validate_runtime(self.env)

    def test_missing_frontend_fails(self):
        (self.root / 'index.html').unlink()
        with self.assertRaisesRegex(RuntimeError, 'frontend is missing'):
            entrypoint.validate_runtime(self.env)

    def test_placeholder_secret_fails(self):
        for secret in ('', 'change-this-secret-key-in-production', 'REPLACE_WITH_A_PERSISTENT_RANDOM_VALUE'):
            with self.subTest(secret=secret):
                self.env['JWT_SECRET_KEY'] = secret
                with self.assertRaisesRegex(RuntimeError, 'persistent JWT_SECRET_KEY'):
                    entrypoint.validate_runtime(self.env)

    def test_main_executes_command_without_installer(self):
        with patch.dict(entrypoint.os.environ, self.env, clear=True), patch.object(entrypoint.sys, 'argv', ['entrypoint.py', 'python', '-m', 'uvicorn']), patch.object(entrypoint.os, 'execvp') as execute:
            self.assertEqual(entrypoint.main(), 0)
        execute.assert_called_once_with('python', ['python', '-m', 'uvicorn'])


if __name__ == '__main__':
    unittest.main()
