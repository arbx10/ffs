# Changelog

## Unreleased

- The leak scan catches US and Canadian phone numbers that start with `1-`.
- HEX refuses unsafe colours, fonts and names. A brand name can no longer add lines to a skill header.
- HEX also refuses open brackets, mixed quotes and any value that loads a file.
- HEX stops before the first write when an input file holds broken text.
- Bad input to `hex.py` ends in a plain message, not a traceback.
- Overrides may use degrees in `hsl()`, `var(--token)`, `oklch()`, `oklab()`, `lab()` and `lch()`.
- The Lab family of colours may hold negative numbers.
- HEX refuses `var(--name)` when the name is unknown or makes a loop.
- HEX now calls every `link` you set pinned, never derived.
- HEX now uses a pinned `link` when there is no main colour. Before, it was dropped.
- The brand guide lists every value the cast chose, with its reason and ratio.
- The screen and the JSON report carry the same list. Values you set are marked as yours.
- HEX never writes through a link in the output folder. It never writes over its own base.
- HEX contrast words follow the ratio. Under 3 to 1 means decoration only, never text.
- HEX also checks `muted`, `rule` and `heading` on the page ground. A weak `rule` warns and fails `--strict`.
- HEX derives colours against your overrides, and keeps alpha values as typed.
- `hex.py diff base` works from any folder.
- Logos keep their file type. The fork's decisions file no longer holds a private path.
- The sampler and the hex sheet fit a phone. RankChart sets its first number in `ink`.
- The ten component previews now block scripts, as the Cover page does.
- Every preview page, sampler and hex sheet now has one `<main>` landmark.
- The leak scan stops on a bad `DENYLIST` path and finds more phone shapes.
- The leak scan also stops when the folder is missing.
- The leak scan stops when the `DENYLIST` file is not UTF-8 text.
- The leak scan reads file names and every text file. It finds keys, tax numbers, chat links and more private links.
- A phone number at the end of a sentence no longer slips past the leak scan. One very long line no longer slows it.
- A pinned action id now passes the leak scan only on a step line.
- The packer leaves out hidden files, such as `.env`, and names each one.
- TTKL has two triggers in every place: typing TTKL, or saying Tatkal.
- `tools/pack.py --check` compares each zip with its source. The zips in `dist/` are rebuilt.
- The check also finds a zip with no skill. An unknown flag builds nothing.
- The check workflow pins its two actions to commits.
- An overridden token's note now marks the base note as the base's.
- A token kept from the base says so when its ground has changed.
- A fork's guide says its component guides quote base ratios.
- A fork's guide no longer tells you to set text in a failing `link`.
- HEX flags every FAIL and offers a fix. It changes a colour only on your yes.
- HEX lists the files and asks before any wipe, even an ordered one.
- HEX adds a brand constant only when the user names one.
- HEX says that a weak `rule` leaves focus rings weak too.
- TTKL keeps its answer shape when it holds a risky step.
- The Eyebrow guide names `surface` as the better ground.
- The skill guides now say more plainly what `--strict`, wiping and "Unchecked: nothing" mean.
- The TTKL safety line is now a rule. The README names its contrast section plainly.
- The README picture now says that HEX checks 19 colour pairs.
- A line about Raj sits under "Made by" in the README. It comes from `about` in `credits.json`.
- The places notice now names Canada. It leaves out Quebec.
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
