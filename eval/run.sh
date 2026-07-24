#!/usr/bin/env bash
# 跑 before/after 样例,演示 check.py 的判分。
cd "$(dirname "$0")/.." || exit 1
echo "=== before.md (AI 默认) ==="
python3 check.py eval/before.md
echo
echo "=== after.md (过了说人话) ==="
python3 check.py eval/after.md
