import subprocess
from unittest.mock import patch, MagicMock
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from school.models import ServerOperation
from school.management.commands.server_worker import run_pending
from deploy.update_site import deploy


@override_settings(SERVER_CONTROL_ENABLED=True)
class ServerStatusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_superuser('owner', password='test-password')
        cls.editor = get_user_model().objects.create_user('editor', is_staff=True)

    def setUp(self):
        self.job = ServerOperation.objects.create(pk=1, heartbeat=timezone.now())
        self.client.force_login(self.owner)

    def submit(self, **kwargs):
        return self.client.post(reverse('cms-status-action'), {'operation': 'restart', 'confirm': 'yes', **kwargs})

    def test_page_and_access(self):
        with patch('school.server_status.git_value', return_value='main'):
            self.assertContains(self.client.get(reverse('cms-status')), 'Szerver státusz')
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(reverse('cms-status')).status_code, 403)
        self.assertEqual(self.submit().status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('cms-status')).status_code, 302)

    def test_post_and_csrf_required(self):
        self.assertEqual(self.client.get(reverse('cms-status-action')).status_code, 405)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(reverse('cms-status-action'), {'operation': 'restart', 'confirm': 'yes'}).status_code, 403)

    def test_queue_and_duplicate(self):
        self.submit()
        self.submit(operation='update')
        self.job.refresh_from_db()
        self.assertEqual((self.job.state, self.job.operation, self.job.requested_by), ('queued', 'restart', 'owner'))

    def test_disabled_offline_invalid_unconfirmed(self):
        with override_settings(SERVER_CONTROL_ENABLED=False):
            self.submit()
        self.submit(operation='arbitrary-command')
        self.submit(confirm='no')
        self.job.heartbeat = None
        self.job.save()
        self.submit()
        self.job.refresh_from_db()
        self.assertEqual(self.job.state, 'idle')

    @patch('school.management.commands.server_worker.subprocess.Popen')
    def test_worker_success_and_no_repeat(self, popen):
        process = popen.return_value.__enter__.return_value
        process.poll.return_value = 0
        process.returncode = 0
        self.submit()
        self.assertTrue(run_pending({'restart': ['fixed-program', 'fixed-arg']}))
        self.assertFalse(run_pending({'restart': ['fixed-program', 'fixed-arg']}))
        self.job.refresh_from_db()
        self.assertEqual(self.job.state, 'succeeded')
        self.assertEqual(popen.call_args.args[0], ['fixed-program', 'fixed-arg'])
        self.assertEqual(popen.call_count, 1)

    @patch('school.management.commands.server_worker.subprocess.Popen', side_effect=OSError('secret'))
    def test_worker_failure_does_not_expose_output(self, popen):
        self.submit()
        run_pending({'restart': ['fixed-program']})
        self.job.refresh_from_db()
        self.assertEqual(self.job.state, 'failed')
        self.assertNotIn('secret', self.job.result)


class DeploymentTests(TestCase):
    def config(self):
        import sys
        return {'branch': 'main', 'stop': [sys.executable, 'stop'], 'start': [sys.executable, 'start']}

    @patch('deploy.update_site.run')
    def test_dirty_checkout_never_stops_service(self, run):
        run.side_effect = [MagicMock(), MagicMock(stdout='main'), MagicMock(stdout=' M file')]
        with self.assertRaises(RuntimeError):
            deploy(self.config())
        self.assertEqual(run.call_count, 3)

    @patch('deploy.update_site.run')
    def test_backup_before_merge_and_start_last(self, run):
        run.return_value.stdout = ''
        run.side_effect = [MagicMock(), MagicMock(stdout='main'), MagicMock(stdout=''),
                           MagicMock(), MagicMock(stdout='abc123'), *[MagicMock() for _ in range(9)]]
        deploy(self.config())
        calls = [c.args[0] for c in run.call_args_list]
        self.assertEqual(calls[6], self.config()['stop'])
        self.assertEqual(calls[7][2], 'backup_site')
        self.assertEqual(calls[8], ['git', 'merge', '--ff-only', 'abc123'])
        self.assertEqual(calls[-1], self.config()['start'])

    @patch('deploy.update_site.run')
    def test_backup_failure_does_not_install_or_start(self, run):
        run.side_effect = [MagicMock(), MagicMock(stdout='main'), MagicMock(stdout=''), MagicMock(),
                           MagicMock(stdout='abc123'), MagicMock(), MagicMock(), subprocess.CalledProcessError(1, 'backup')]
        with self.assertRaises(subprocess.CalledProcessError):
            deploy(self.config())
        self.assertEqual(run.call_count, 8)
