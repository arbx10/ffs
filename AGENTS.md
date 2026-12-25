# Notes for coding agents

This repository holds three Agent Skills. Each lives in `skills/<name>/` with a `SKILL.md`.

## Layout

- `skills/fds` is the base design system. `skills/hex/base` is a copy of it.
- Never edit `skills/hex/base` by hand. Edit `skills/fds`, then run `sh tools/sync-base.sh`.
- `tokens.css` and `sampler.html` are generated. The sync script rebuilds them.
- `tools/ship.txt` lists every file that ships. A new file under `skills/` needs a line there.
- `examples/tara` is generated from its `decisions.json`. A test checks that it still matches.

## Commands

```sh
python3 -m unittest discover -s tests     # tests, standard library only
sh tools/sync-base.sh                     # copy FDS into HEX
sh tools/release.sh                       # header checks, tests, leak scan, packing
sh tools/new-skill.sh <name>              # start a skill from the template
```

## Rules

- Python 3 standard library only. No packages.
- Scripts never delete a user's files.
- Every colour in prose carries its hex code.
- Mark each legal fact as read, with its date. If not read, call it a lead.
- Never state a country's law from memory. Open the source.
- No personal data, no client names and no private links in this repository.
- The one exception is the author's public credits. They live in `credits.json`.
- After you change `credits.json`, run `python3 tools/credits.py`. A test checks it.
- Prose style: short sentences, no long dashes, no emojis, British spelling.
