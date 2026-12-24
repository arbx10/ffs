#!/bin/sh
# Set the GitHub home of this repo in every file that shows an install command.
# Usage: sh tools/set-home.sh <owner>     for example: sh tools/set-home.sh my-org
set -eu
# The owner goes into a sed command. Only a real GitHub name may pass.
case "${1:-}" in
    ''|-*|*[!A-Za-z0-9-]*) echo "usage: sh tools/set-home.sh <owner>   (letters, digits, hyphens)"; exit 2 ;;
esac
for f in $(grep -rlE '(OWNER|arbx10)/(ffs|RANG)' --include='*.md' --include='*.json' --include='*.yml' . 2>/dev/null | grep -v '^./tools/'); do
    sed -E "s#(OWNER|arbx10)/(ffs|RANG)#$1/\2#g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
    echo "set: $f"
done
