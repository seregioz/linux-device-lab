import hashlib
from pathlib import Path
import subprocess
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_reproducible_bundle_and_manifest(self):
        command = [sys.executable, str(ROOT / 'tools/package.py')]
        subprocess.run(command, check=True, capture_output=True)
        path = ROOT / 'dist/linux-device-lab-source.zip'
        first = hashlib.sha256(path.read_bytes()).hexdigest()
        subprocess.run(command, check=True, capture_output=True)
        self.assertEqual(first, hashlib.sha256(path.read_bytes()).hexdigest())
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            self.assertFalse(any('/.venv/' in name or '.private.json' in name or name.endswith('known_hosts') for name in names))
            self.assertIn('linux-device-lab/LICENSE', names)
            self.assertIn('linux-device-lab/.github/workflows/ci.yml', names)
            for line in archive.read('linux-device-lab/SHA256SUMS.txt').decode().splitlines():
                digest, relative = line.split('  ', 1)
                self.assertEqual(digest, hashlib.sha256(archive.read('linux-device-lab/' + relative)).hexdigest())


if __name__ == '__main__':
    unittest.main()
