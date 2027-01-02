#!/bin/sh
# Release check for this repo. POSIX sh and python3. Nothing else.
# 1. Every skill has a valid header, and is listed in the README and the marketplace file.
# 2. HEX's base equals the FDS skill.   3. No Google font links. Tests pass. Leak scan is clean.
# 5. Rebuild dist/<name>.zip and dist/<name>.skill from the files in tools/ship.txt, then check each zip.
# Usage: sh tools/release.sh            (run from the repo root)
#        sh tools/release.sh --publish  (also fails while the OWNER placeholder remains)
#        NO_SKIPS=1 sh tools/release.sh  (also fails when a test was skipped. The workflow sets it)

set -eu
fail=0

for d in skills/*/; do
    name=$(basename "$d")
    f="${d}SKILL.md"
    [ -f "$f" ] || { echo "MISSING: $f"; fail=1; continue; }
    head -n 1 "$f" | grep -qx -- '---' || { echo "BAD HEADER: $f"; fail=1; }
    grep -qx "name: $name" "$f" || { echo "NAME MISMATCH: $f"; fail=1; }
    grep -q '^description: ' "$f" || { echo "NO DESCRIPTION: $f"; fail=1; }
    grep -qx 'license: MIT' "$f" || { echo "NO MIT LICENCE LINE: $f"; fail=1; }
    grep -q "(skills/$name)" README.md || { echo "NOT IN README: $name"; fail=1; }
    grep -q "\"./skills/$name\"" .claude-plugin/marketplace.json || { echo "NOT IN MARKETPLACE: $name"; fail=1; }
done

diff -r -x SKILL.md -x LICENSE skills/fds skills/hex/base > /dev/null || { echo "HEX BASE DIFFERS FROM FDS: run sh tools/sync-base.sh"; fail=1; }
cmp -s LICENSE skills/hex/base/LICENSE || { echo "HEX BASE LICENCE DIFFERS: run sh tools/sync-base.sh"; fail=1; }

if grep -rnE 'fonts\.(googleapis|gstatic)\.com' skills examples templates; then
    echo "GOOGLE FONT LINK: self-host the font (legal check 2)"; fail=1
fi

log=$(mktemp)
python3 -m unittest discover -s tests -q 2> "$log" || fail=1
cat "$log" >&2
if [ "${NO_SKIPS:-}" = "1" ] && grep -q '^OK (.*skipped=' "$log"; then
    echo "A TEST WAS SKIPPED: run on a system that can run them all"; fail=1
fi
rm -f "$log"
python3 tools/leakscan.py . || fail=1

if grep -rq 'OWNER/RANG' README.md docs 2>/dev/null; then
    if [ "${1:-}" = "--publish" ]; then
        echo "OWNER PLACEHOLDER REMAINS: run sh tools/set-home.sh <owner>"; fail=1
    else
        echo "note: the OWNER placeholder remains. Run sh tools/set-home.sh <owner> before you publish."
    fi
fi

if [ "$fail" -ne 0 ]; then
    echo "release: stopped, fix the lines above"
    exit 1
fi

python3 tools/pack.py
python3 tools/pack.py --check
echo "release: ok, $(ls dist/*.skill | wc -l | tr -d ' ') skills in dist/"
