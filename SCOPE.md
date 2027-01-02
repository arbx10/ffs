# RANG: scope

Read from the code on 25 Dec 2026. Update this file when the code changes.

## What it does and who uses it

- Three open skills that turn one name and one colour into a design system.
- FDS is the base. HEX makes a fork of it. TTKL gives quick answers.
- Users: founders, designers, developers and anyone with an agent that reads skills.

## Stack and hosting

- Markdown skills, design tokens in JSON and CSS, and HTML previews.
- Scripts use Python 3 and its standard library only, plus small shell helpers.
- GitHub hosts the source and the ZIPs in `dist/`. No server runs.
- GitHub Actions runs the checks on each push and pull request.

## Data it stores

- No user data. There is no database.
- HEX reads your `decisions.json` and writes a folder on your own computer.
- The repo keeps one worked example for Tara, a made-up brand.

## Logins, payments and outside APIs

- Logins: none.
- Payments: none.
- Outside APIs: none. The scripts make no network calls.
- Installing a skill uses Claude, or another agent, under your own account.

## What worries us most

- A passing contrast check covers a fixed list of colour pairs, not every use.
- A fork is not legal clearance for a name or a palette.
- The HEX copy of the base can drift if somebody edits it by hand.
- The leak scan cannot read pictures, fonts, PDFs or ZIPs.
- It matches shapes. It cannot know a name, or a password with no label.
- It misses about 1 in 100 random mixed ids of 20 to 27 characters.
- It misses up to 6 in 100 when such an id has no capitals. Read each change by eye too.

## What users should not touch

- `skills/hex/base`. Edit `skills/fds`, then run `sh tools/sync-base.sh`.
- `tokens.css` and `sampler.html`. The sync script rebuilds them.
- `examples/tara`, except `decisions.json`. The rest is generated.
- ZIPs in `dist/`. `sh tools/release.sh` makes them.
- The credits block in the README. `tools/credits.py` writes it.
