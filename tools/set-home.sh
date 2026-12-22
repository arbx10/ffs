#!/bin/sh
# Set the GitHub home of this repo in every file that shows an install command.
# Usage: sh tools/set-home.sh <owner>     for example: sh tools/set-home.sh my-org
set -eu
[ -n "${1:-}" ] || { echo "usage: sh tools/set-home.sh <owner>"; exit 2; }
for f in $(grep -rl 'OWNER/RANG' --include='*.md' --include='*.json' --include='*.yml' . 2>/dev/null | grep -v '^./tools/'); do
    sed "s#OWNER/RANG#$1/RANG#g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
    echo "set: $f"
done
