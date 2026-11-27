"""生成 MANIFEST.sha256：全部入仓文件的 SHA256 清单。

排除：MANIFEST.sha256 自身、.venv、.tmp-pip、__pycache__、.pytest_cache、
.git，以及自测输出日志 evidence/selftest-setup-sh-20261127.log
（该日志是 setup.sh 的输出文件，写入即改变自身哈希，无法列入清单自证；
日志仍在仓内，README 已写明）。
用法：python3 scripts/make_manifest.py
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", ".tmp-pip", "__pycache__", ".pytest_cache"}
SKIP_FILES = {"MANIFEST.sha256", "evidence/selftest-setup-sh-20261127.log"}


def main() -> None:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(ROOT))
        if rel in SKIP_FILES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        files.append((rel, path))
    lines = []
    for rel, path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append("%s  %s" % (digest, rel))
    (ROOT / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    print("MANIFEST: %d files" % len(lines))


if __name__ == "__main__":
    main()
