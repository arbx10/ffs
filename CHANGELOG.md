# Changelog

## Unreleased

- A line about Raj sits under "Made by" in the README. It comes from `about` in `credits.json`.
- The places notice now ends: This notice does not change the MIT licence. The zips in `dist/` are rebuilt.
- The product is now RANG. The marketplace and the bundle plugin are now named `rang`.
- An old `ffs` install keeps working. To switch, run `claude plugin marketplace remove ffs`, then install again.
- `tools/set-home.sh` now points the install lines at your fork. Before, it changed nothing.
- `skills/hex` and `examples/tara` now hold their licence files.

## 0.1.0, 21 Dec 2026

First public release.

- FDS, the Forever Design System: tokens, type, ten components and a sampler.
- FDS bundles the Ubuntu font in `assets/fonts`, with its licence. No page calls Google Fonts.
- HEX: casts a full fork of FDS from a decisions file, with `hex.py`.
- HEX writes the font faces into `tokens.css` and copies the fonts into each fork.
- TTKL: the express lane for quick answers.
- Tools: release check, leak scan, packer, base sync and a new skill starter.
- The release check stops on any Google font link.
- Install steps, a README in each skill folder, and conduct, security and notice files.
- A licence file in each skill folder.
- A notice that the project is not affiliated with Anthropic.
- The install line names no Claude Code version.
- Credits for the author, Raj Basu, in `CREDITS.md` and the README.
- One source for credits, `credits.json`. `tools/credits.py` writes both files from it.
- A test fails when the credits drift from `credits.json`.
- Every skill zip now carries `CREDITS.md` and `LICENSE`.
- The leak scan lets through the credits email and phone, and nothing else.
- Ubuntu now ships as Canonical's unmodified TrueType files, with its copyright line.
- A places notice in the README, NOTICE and CREDITS files, and in each skill README. The MIT text is unchanged.
- The skill zips sit in `dist/`. The README links each one.
- 29 tests.
