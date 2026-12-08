#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -I tools/lint.py

for d in skills/*/scripts/tests; do
  [ -d "$d" ] || continue
  echo "tests: $d"
  python3 -I -m unittest discover -s "$d" -p 'test_*.py'
done

for f in skills/*/scripts/*/test/*.test.mjs; do
  [ -f "$f" ] || continue
  echo "tests: $f"
  node --test "$f"
done

if [ -f .git/info/denylist.txt ] && [ -f .git/hooks/denylist_scan.py ]; then
  python3 -I .git/hooks/denylist_scan.py --all
fi
echo "all checks passed"
