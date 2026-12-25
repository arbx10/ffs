#!/bin/sh
# Start a new skill from the template.
# Usage: sh tools/new-skill.sh <name>     lower case letters, digits and hyphens
set -eu
LC_ALL=C; export LC_ALL   # so a-z means plain letters only
name="${1:-}"
usage() { echo "usage: sh tools/new-skill.sh <name>   (lower case, digits, hyphens)"; exit 2; }
# case reads the whole value. grep reads line by line, so a second line could hold a path.
case "$name" in *[!a-z0-9-]*|[!a-z]*) usage ;; esac
[ "${#name}" -ge 2 ] && [ "${#name}" -le 41 ] || usage
[ ! -e "skills/$name" ] || { echo "skills/$name already exists. Nothing was changed."; exit 1; }
mkdir -p "skills/$name"
sed "s/skill-name/$name/g" templates/skill-template/SKILL.md > "skills/$name/SKILL.md"
echo "made skills/$name/SKILL.md"
echo "next: write it, add it to README.md, .claude-plugin/marketplace.json and tools/ship.txt, then run sh tools/release.sh"
