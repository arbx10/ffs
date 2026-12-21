#!/bin/sh
# Copy the FDS skill into HEX as its base, so HEX works when installed alone.
# Nothing is deleted. Run from the repo root: sh tools/sync-base.sh
set -eu
python3 skills/hex/scripts/hex.py css skills/fds/tokens.json > skills/fds/tokens.css.new
mv skills/fds/tokens.css.new skills/fds/tokens.css
mkdir -p skills/hex/base
python3 skills/hex/scripts/hex.py sampler skills/fds/tokens.json > skills/fds/sampler.html.new
mv skills/fds/sampler.html.new skills/fds/sampler.html
for f in tokens.json tokens.css README.md sampler.html; do
    cp "skills/fds/$f" "skills/hex/base/$f"
done
cp LICENSE skills/hex/base/LICENSE
cp -R skills/fds/components skills/fds/assets skills/hex/base/
echo "sync-base: ok"
