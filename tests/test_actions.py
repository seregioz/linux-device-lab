import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

module = None
if os.name != 'nt':
    spec = importlib.util.spec_from_file_location('service_action', Path(__file__).resolve().parents[1] / 'linux/service_action.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)


@unittest.skipIf(module is None, 'Linux flock required')
class ActionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state_patch = patch.object(module, 'STATE', self.root)
        self.state_patch.start()
        self.addCleanup(self.state_patch.stop)

    def execute(self, action, states, error=None):
        clock = iter(range(0, 200, 10))
        output = io.StringIO()
        with patch.object(sys, 'argv', ['service_action.py', action, '--actor', 'tester']), \
             patch.object(module, 'query', side_effect=states), \
             patch.object(module.subprocess, 'run', side_effect=error), \
             patch.object(module.time, 'monotonic', side_effect=lambda: next(clock)), \
             contextlib.redirect_stdout(output):
            status = module.main()
        return status, json.loads(output.getvalue())

    def test_restart_requires_new_running_process(self):
        status, result = self.execute('restart', [dict(ActiveState='active', MainPID='10'), dict(ActiveState='active', MainPID='11')])
        self.assertEqual(status, 0)
        self.assertTrue(result['success'])
        self.assertEqual(result['actor'], 'tester')

    def test_same_pid_does_not_pass_restart(self):
        status, result = self.execute('restart', [dict(ActiveState='active', MainPID='10')] * 2)
        self.assertEqual(status, 1)
        self.assertFalse(result['success'])

    def test_inactive_service_reported_as_failure(self):
        status, result = self.execute('status', [dict(ActiveState='inactive', MainPID='0')] * 2)
        self.assertEqual(status, 1)
        audit = json.loads((self.root / 'actions.jsonl').read_text())
        self.assertFalse(audit['success'])

    def test_permission_error_is_audited(self):
        error = subprocess.CalledProcessError(1, ['sudo'])
        status, result = self.execute('restart', [dict(ActiveState='active', MainPID='10')], error)
        self.assertEqual(status, 1)
        self.assertIn('CalledProcessError', result['error'])
        self.assertTrue((self.root / 'actions.jsonl').exists())

    def test_audit_rotation(self):
        (self.root / 'actions.jsonl').write_text('{"old":true}\n')
        with patch.object(module, 'MAX_AUDIT_BYTES', 1):
            status, _ = self.execute('status', [dict(ActiveState='active', MainPID='10')] * 2)
        self.assertEqual(status, 0)
        self.assertIn('old', (self.root / 'actions.jsonl.1').read_text())
        self.assertNotIn('old', (self.root / 'actions.jsonl').read_text())

    def test_arbitrary_target_rejected(self):
        with patch.object(sys, 'argv', ['service_action.py', 'restart', 'other.service']), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                module.main()
        self.assertEqual(result.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
