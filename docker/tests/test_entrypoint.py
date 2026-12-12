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
        for name in ('uploads', 'logs'):
            (self.root / name).mkdir()
        (self.root / 'index.html').write_text('frontend', encoding='utf8')
        self.env = {
            'DATABASE_URL': 'postgresql+psycopg://learning@db:5432/learning_platform',
            'UPLOAD_DIR': str(self.root / 'uploads'),
            'LOG_DIR': str(self.root / 'logs'),
            'FRONTEND_INDEX_PATH': str(self.root / 'index.html'),
            'JWT_SECRET_KEY': 'test-only-persistent-key',
        }

    def test_postgres_needs_no_local_database_files(self):
        entrypoint.validate_runtime(self.env)
        self.assertFalse((self.root / 'data').exists())
        self.assertEqual(list((self.root / 'uploads').iterdir()), [])

    def test_rejects_missing_or_sqlite_database(self):
        for url in ('', 'sqlite+aiosqlite:///local.db'):
            with self.subTest(url=url):
                self.env['DATABASE_URL'] = url
                with self.assertRaisesRegex(RuntimeError, 'DATABASE_URL'):
                    entrypoint.validate_runtime(self.env)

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
