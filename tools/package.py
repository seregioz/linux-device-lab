#!/usr/bin/env python3
"""Build the reviewed source tree with a SHA-256 manifest."""
import hashlib
import zipfile

from release_check import ROOT, check, source_files

problems = check()
if problems:
    raise SystemExit("\n".join(problems))
target = ROOT / "dist" / "linux-device-lab-source.zip"
target.parent.mkdir(exist_ok=True)
manifest = []
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in source_files():
        relative = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        manifest.append(hashlib.sha256(data).hexdigest() + "  " + relative)
        info = zipfile.ZipInfo("linux-device-lab/" + relative, date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
        archive.writestr(info, data)
    info = zipfile.ZipInfo("linux-device-lab/SHA256SUMS.txt", date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, "\n".join(manifest) + "\n")
print(target)
