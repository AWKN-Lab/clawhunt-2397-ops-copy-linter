#!/usr/bin/env bash
# ClawHunt #2397 (S5-OPS-006) 一键复跑：pytest + 变异自证 + MANIFEST 校验。
# 通过时打印 SELFTEST: PASS，并把本次输出写入
# evidence/selftest-setup-sh-20261127.log（该日志不进 MANIFEST，见 README）。
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .tmp-pip
export TMPDIR="$PWD/.tmp-pip"  # 本机 /tmp 为 512M tmpfs 且已满，pip 不用 /tmp
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q pytest
echo "== 1/3 pytest =="
.venv/bin/python -m pytest -q tests/
echo "== 2/3 mutation check =="
.venv/bin/python scripts/mutation_check.py
echo "== 3/3 MANIFEST =="
sha256sum -c MANIFEST.sha256
{
  echo "SELFTEST run: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "pytest: PASS (see step 1/3 output above)"
  echo "mutation check: PASS (see step 2/3 output above)"
  echo "MANIFEST: OK (see step 3/3 output above)"
  echo "SELFTEST: PASS"
} | tee evidence/selftest-setup-sh-20261127.log
