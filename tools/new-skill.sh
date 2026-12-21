#!/bin/sh
# Start a new skill from the template.
# Usage: sh tools/new-skill.sh <name>     lower case letters, digits and hyphens
set -eu
name="${1:-}"
echo "$name" | grep -Eq '^[a-z][a-z0-9-]{1,40}$' || { echo "usage: sh tools/new-skill.sh <name>   (lower case, digits, hyphens)"; exit 2; }
[ ! -e "skills/$name" ] || { echo "skills/$name already exists. Nothing was changed."; exit 1; }
mkdir -p "skills/$name"
sed "s/skill-name/$name/g" templates/skill-template/SKILL.md > "skills/$name/SKILL.md"
echo "made skills/$name/SKILL.md"
echo "next: write it, add it to README.md and .claude-plugin/marketplace.json, then run sh tools/release.sh"
