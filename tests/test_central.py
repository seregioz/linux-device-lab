import hashlib
import http.cookiejar
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch
import urllib.error
import urllib.request

SOURCE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('lab_server', SOURCE / 'central/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        cls.base = 'http://127.0.0.1:' + str(cls.http.server_port)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()

    def setUp(self):
        self.password = 'fixture-only-not-a-real-password'
        salt = bytes(range(16))
        server.CONFIG.clear()
        server.CONFIG.update(username='tester', salt=salt.hex(),
                             password_hash=hashlib.pbkdf2_hmac('sha256', self.password.encode(), salt, 250000).hex(),
                             device_host='example.test', device_id='example-01', origin=self.base)
        server.SESSIONS.clear()
        server.ATTEMPTS.clear()
        server.JOB = None
        server.CACHE.update(data=None, error=None, checked_at=None, collecting=False)
        self.client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(self, path, body=None, csrf=None, origin=None):
        headers = {'Origin': origin or self.base}
        if csrf:
            headers['X-CSRF-Token'] = csrf
        data = None if body is None else json.dumps(body).encode()
        if data:
            headers['Content-Type'] = 'application/json'
        try:
            with self.client.open(urllib.request.Request(self.base + path, data=data, headers=headers), timeout=5) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def login(self):
        self.assertEqual(self.request('/api/login', {'username': 'tester', 'password': self.password})[0], 200)
        return self.request('/api/session')[1]['csrf']

    def test_requires_authentication(self):
        self.assertEqual(self.request('/api/state')[0], 401)

    def test_rejects_cross_origin_login(self):
        self.assertEqual(self.request('/api/login', {}, origin='http://example.test')[0], 403)

    def test_wrong_password(self):
        self.assertEqual(self.request('/api/login', {'username': 'tester', 'password': 'wrong'})[0], 401)

    def test_login_csrf_logout(self):
        token = self.login()
        self.assertEqual(self.request('/api/action', {'action': 'restart'})[0], 403)
        self.assertEqual(self.request('/api/state')[1]['device']['id'], 'example-01')
        self.assertEqual(self.request('/api/logout', {}, token)[0], 200)
        self.assertEqual(self.request('/api/state')[0], 401)

    def test_rejects_unknown_action(self):
        token = self.login()
        self.assertEqual(self.request('/api/action', {'action': 'reboot'}, token)[0], 400)

    def test_session_expiration(self):
        self.login()
        for session in server.SESSIONS.values():
            session['expires'] = time.time() - 1
        self.assertEqual(self.request('/api/state')[0], 401)

    def test_concurrent_action_rejected(self):
        token = self.login()
        server.JOB = {'state': 'running'}
        self.assertEqual(self.request('/api/action', {'action': 'restart'}, token)[0], 409)

    def test_action_is_queued_with_authenticated_actor(self):
        token = self.login()
        with patch.object(server, 'POOL') as pool:
            self.assertEqual(self.request('/api/action', {'action': 'status'}, token)[0], 202)
            self.assertEqual(pool.submit.call_args.args[1:3], ('status', 'tester'))

    def test_malformed_utf8_rejected(self):
        request = urllib.request.Request(self.base + '/api/login', data=b'\xff', headers={'Origin': self.base})
        with self.assertRaises(urllib.error.HTTPError) as result:
            self.client.open(request)
        self.assertEqual(result.exception.code, 400)

    def test_login_rate_limit(self):
        server.ATTEMPTS.extend([time.time()] * 10)
        self.assertEqual(self.request('/api/login', {})[0], 429)


class WorkerTests(unittest.TestCase):
    def setUp(self):
        server.CACHE.update(data={'retained': True}, error=None, collecting=False)

    def test_refresh_admission_is_bounded(self):
        with patch.object(server, 'POOL') as pool:
            self.assertTrue(server.request_refresh())
            self.assertFalse(server.request_refresh())
            pool.submit.assert_called_once()

    def test_connection_failure_preserves_previous_data(self):
        with patch.object(server, 'ssh', side_effect=RuntimeError('offline')):
            server.refresh()
        self.assertEqual(server.CACHE['data'], {'retained': True})
        self.assertTrue(server.CACHE['error'])
        self.assertFalse(server.CACHE['collecting'])

    def test_success_replaces_cache(self):
        with patch.object(server, 'ssh', return_value={'diagnostic': {}, 'actions': []}):
            server.refresh()
        self.assertIsNone(server.CACHE['error'])
        self.assertIn('diagnostic', server.CACHE['data'])

    def test_action_failure_not_reported_as_success(self):
        with patch.object(server, 'ssh', side_effect=RuntimeError('timeout')), patch.object(server, 'request_refresh'):
            server.action_worker('restart', 'tester', 'example-job')
        self.assertEqual(server.JOB['state'], 'failed')

    def test_ssh_key_uses_pinned_host(self):
        server.CONFIG.update(device_host='example.test', ssh_user='lab', known_hosts='fixture', ssh_key='key-file')
        client = Mock()
        stdout = Mock()
        stdout.read.return_value = b'{}'
        stdout.channel.recv_exit_status.return_value = 0
        client.exec_command.return_value = (Mock(), stdout, Mock())
        with patch.object(server.paramiko, 'SSHClient', return_value=client):
            server.ssh('fixture-command')
        client.load_host_keys.assert_called_once_with('fixture')
        self.assertEqual(client.connect.call_args.kwargs['key_filename'], 'key-file')
        self.assertFalse(client.connect.call_args.kwargs['allow_agent'])
        client.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
