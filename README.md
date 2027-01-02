<h1 align="center">RANG</h1>

<p align="center">
  <strong>RANG is Hindi for colour.</strong><br>
  Three open skills. One name and one colour become a full design system.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-0B1F3A?style=flat-square" alt="MIT licence"></a>
  <a href="https://github.com/arbx10/ffs/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/arbx10/ffs/check.yml?style=flat-square&label=checks&color=1A70CA" alt="Checks"></a>
  <img src="https://img.shields.io/badge/skills-3-1A70CA?style=flat-square" alt="3 skills">
  <img src="https://img.shields.io/badge/dependencies-none-F2B705?style=flat-square" alt="No dependencies">
  <img src="https://img.shields.io/badge/format-Agent%20Skills-0B1F3A?style=flat-square" alt="Agent Skills format">
</p>

<p align="center">
  <img src="docs/assets/one-base-three-casts.png" alt="One base, any brand. The FDS base beside two forks made by HEX, each with its own colours and checked contrast." width="880">
</p>

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

## What FFS was, and why RANG

This repo started life as FFS, the Favstar Forever System.
Favstar is the company. Forever is how long a design system should last.
System is the part that usually falls apart by Thursday.

Yes, FFS also stands for "for f\*\*\*'s sake". That was the joke.
It is the sigh you make when the brand blue drifts again.
Or the groan when contrast fails an hour before launch.
FFS was built, with love, so you make those noises less often.
We are a comedy startup. We take colour seriously and ourselves far less so.

The name grew up. RANG is Hindi for colour, and colour is the whole job.
The skills, the checks and the jokes have not changed.

## Who it is for

- Founders who need a design system in one afternoon.
- Designers who want an open base to fork for each client.
- Developers who want design tokens they can read and test.
- Anyone who uses Claude or another agent that reads Agent Skills.

## Install

**Claude apps (claude.ai and Claude Desktop).**

1. Download a skill zip: [fds](dist/fds.zip), [hex](dist/hex.zip) or [ttkl](dist/ttkl.zip).
2. Open Plugins in the sidebar. Select Add, then Upload plugin.
3. Choose the zip. The skill then shows in your plugins list.

You can also build the zips yourself. `sh tools/release.sh` writes them to `dist/`.

**Claude Code.** One step per skill, on a current Claude Code release:

```
/plugin install rang --marketplace arbx10/ffs
/plugin install fds --marketplace arbx10/ffs
/plugin install hex --marketplace arbx10/ffs
/plugin install ttkl --marketplace arbx10/ffs
```

The first line installs all three skills at once. Use that line, or the single skill lines, not both.
On an older version, add the marketplace first:

```
/plugin marketplace add arbx10/ffs
/plugin install rang@rang
```

Added the old `ffs` marketplace before? Run `/plugin marketplace remove ffs` first.

**Any agent that reads Agent Skills:**

```sh
npx skills add arbx10/ffs
```

Or copy a folder from `skills/` into your agent's skills folder.

There is no build step. There are no dependencies. The scripts need only Python 3.

## What it does

| Skill | Stands for | What you get |
| --- | --- | --- |
| [HEX](skills/hex) | Hex codes, and a spell | A full fork of the design system, cast from your choices |
| [FDS](skills/fds) | Forever Design System | The open base: tokens, type and ten components |
| [TTKL](skills/ttkl) | Tatkal, Hindi for "at once" | An express lane for quick answers. It says what it skipped |

## How it works

```
   CHOOSE             CAST IT             USE IT
 ┌──────────┐       ┌──────────┐       ┌──────────────┐
 │ a name   │ ────▶ │   HEX    │ ────▶ │ your design  │
 │ a colour │       │  on FDS  │       │    system    │
 └──────────┘       └──────────┘       └──────────────┘
```

Say it to your agent in plain words:

> Cast a design system for my tea brand Tara. Four letters TARA. Main colour #F2A541.

HEX checks the main colour pairs and derives a link that passes.
It then builds the system on FDS.
Use TTKL any time you want the short answer first.

## Try it in one minute

You do not need an agent for this part.

```sh
git clone https://github.com/arbx10/ffs && cd ffs

python3 skills/hex/scripts/hex.py cast examples/tara/decisions.json --out ./tara
```

Then open `tara/sampler.html` in a browser.

The cast prints what it changed, and why. This is part of the output:

```
cast: Tara Design System -> ./tara
  link           #0097df -> #91560A
  hero           {link} -> #F2A541
  on-hero        new -> #333333
  chosen by the cast:
    link #91560A: the main colour, darkened until it passes 4.5:1. 5.93:1 on surface, 4.53:1 on page-bg.
    on-hero #333333: white fails on hero. Ink passes, 6.15:1.
    on-rule #333333: white fails on rule. Ink passes, 6.15:1.
  ok   link        #91560A on surface       #FFFFFF   5.93:1  needs 4.5
  ok   on-hero     #333333 on hero          #F2A541   6.15:1  needs 4.5
```

The full output also holds five FAIL rows. It says what each may still do.
`rule` and `muted` fail on white and on grey. Use both for decoration only.
`heading` fails on grey for small text. Use it there at 24px or larger.

Tara is a made-up brand here. It has no link to our TARA repo.
Its gold fails as text on white. So HEX chose dark text and a darker link.
The main files of that example sit in [examples/tara](examples/tara). Run the cast for the rest.

## Contrast checked by default

HEX checks a fixed list of 19 colour pairs with the WCAG contrast formula.
A brand colour that fails as text can still be a fill.
HEX then picks the text colour that passes. It derives a link that passes too.
The base keeps a few known failures. The table marks each one as FAIL.
It always tells you which values a machine chose.

## What is in the box

```
skills/        three skills, one folder each
  fds/         tokens.json, tokens.css, ten components, a sampler
  hex/         the fork maker, hex.py and its copy of the base
  ttkl/        the express lane, one file
examples/      a worked example you can rebuild
templates/     a blank skill to start from
tools/         release, leak scan, packing and helpers
tests/         168 tests, standard library only
docs/          two builds, adding a skill
```

## Room for more

RANG is built to grow. A new skill is one folder and one file.

```sh
sh tools/new-skill.sh font
```

Read [docs/ADD-A-SKILL.md](docs/ADD-A-SKILL.md) first. It is short.

Skills we would love to see next:

- a type picker
- a voice guide
- a logo brief
- a slide builder on FDS

## Fork it

This repository is meant to be forked. Change the colours. Change the name. Ship your own.

- [docs/TWO-BUILDS.md](docs/TWO-BUILDS.md) shows how to keep a private layer beside the public core.
- `sh tools/release.sh` runs the tests, the leak scan and the packer.
- `sh tools/set-home.sh your-name` points the install commands at your fork.

## Tested

- 168 tests cover colour maths, the fork maker and hostile input. They cover fonts, tools and credits too.
- HEX was back-tested against two brand systems that people had built by hand.
- Both forks matched the hand-built systems on every colour token.
- In one of them HEX derived the same link colour the designers had chosen.

Run them yourself: `python3 -m unittest discover -s tests`

## Limits

- HEX checks contrast only. A fork is not legal clearance.
- Have a lawyer check a name or a palette where you trade. This is not legal advice.
- The skills guide an agent. Read what it gives you before you rely on it.
- Not affiliated with, endorsed by or sponsored by Anthropic. Claude is a trade mark of Anthropic.

## Sister repo

[RITI](https://github.com/arbx10/raicut-skills) holds open skills for daily work.
It covers a morning brief, house rules, deck rules, brand routing and low usage.

## Contributing

Fixes and new skills are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

Please read the [code of conduct](CODE_OF_CONDUCT.md). Report security problems as [SECURITY.md](SECURITY.md) says.

The house style is plain. Short sentences. No long dashes. No emojis. Hex codes on every colour.

<!-- credits:start (made by tools/credits.py from credits.json, do not edit) -->
## Credits

Made by Raj Basu (Aparajit Basu).

Raj is a pretty weird and goofy guy. Raj keeps trying different things: daydreaming, design, business and building silly little things. Raj keeps having good luck.

- Contact: DM Raj on LinkedIn: <https://www.linkedin.com/in/rajbasu>

Free and open source, under the MIT licence. See [CREDITS.md](CREDITS.md).

Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.
<!-- credits:end -->

## Licence

MIT. Free and open source. See [LICENSE](LICENSE).

Other people's marks and fonts are listed in [NOTICE.md](NOTICE.md).

If RANG saved you an afternoon, a star helps the next person find it.
