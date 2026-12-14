import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('read_state', Path(__file__).resolve().parents[1] / 'linux/read_state.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class StateTests(unittest.TestCase):
    def test_retains_twenty_and_ignores_partial_line(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'latest.json').write_text('{"hostname":"example"}', encoding='utf-8')
            (root / 'actions.jsonl.1').write_text('\n'.join(json.dumps({'id': i}) for i in range(20)), encoding='utf-8')
            (root / 'actions.jsonl').write_text('\n'.join(json.dumps({'id': i}) for i in range(20, 30)) + '\n{"partial":', encoding='utf-8')
            value = module.read_state(root)
            self.assertEqual(value['diagnostic']['hostname'], 'example')
            self.assertEqual([row['id'] for row in value['actions']], list(range(10, 30)))

    def test_missing_audit_does_not_hide_diagnostic(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'latest.json').write_text('{}', encoding='utf-8')
            self.assertEqual(module.read_state(root)['actions'], [])


if __name__ == '__main__':
    unittest.main()
