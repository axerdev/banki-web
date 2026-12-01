import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts import update_pythonanywhere as updater


class UpdateTests(unittest.TestCase):
    @patch.object(updater, 'run')
    def test_dirty_tree_stops_before_backup(self, run):
        run.return_value.stdout = ' M settings.py'
        with self.assertRaises(RuntimeError):
            updater.update()
        self.assertEqual(run.call_count, 1)

    @patch.object(updater, 'run')
    def test_backup_failure_prevents_pull(self, run):
        run.side_effect = [MagicMock(stdout='') for _ in range(4)] + [subprocess.CalledProcessError(1, 'backup')]
        with self.assertRaises(subprocess.CalledProcessError):
            updater.update()
        self.assertEqual(run.call_count, 5)
        self.assertEqual(run.call_args.args[0][2], 'backup_site')

    @patch.object(updater.os, 'utime')
    @patch.object(updater, 'run')
    def test_success_reloads_only_after_static_files(self, run, touch):
        run.return_value.stdout = ''
        with tempfile.TemporaryDirectory() as folder:
            wsgi = Path(folder) / 'app_wsgi.py'
            wsgi.write_text('# original content')
            updater.update(wsgi)
            self.assertEqual(wsgi.read_text(), '# original content')
            touch.assert_called_once_with(wsgi.resolve(), None)
        commands = [c.args[0] for c in run.call_args_list]
        self.assertEqual(commands[4][2], 'backup_site')
        self.assertEqual(commands[5], ['git', 'pull', '--ff-only'])
        self.assertEqual(commands[-1][2], 'collectstatic')

    @patch.object(updater.os, 'utime')
    @patch.object(updater, 'run')
    def test_failed_migration_does_not_reload(self, run, touch):
        def command(args, *rest):
            if 'migrate' in args:
                raise subprocess.CalledProcessError(1, args)
            return MagicMock(stdout='')
        run.side_effect = command
        with tempfile.TemporaryDirectory() as folder:
            wsgi = Path(folder) / 'app_wsgi.py'
            wsgi.touch()
            with self.assertRaises(subprocess.CalledProcessError):
                updater.update(wsgi)
        touch.assert_not_called()

    @patch.object(updater, 'run')
    def test_missing_wsgi_stops_before_changes(self, run):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                updater.update(Path(folder) / 'missing.py')
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
