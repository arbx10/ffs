# HEX: cast the fork

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

HEX casts a full fork of the Forever Design System from a few decisions.

## Use it when

- You want your own design system, built on FDS.
- You have a name and a main colour, and want everything made.
- You want the main colour pairs checked for contrast.

## How to use it

Ask your agent: "Cast the hex for Tara, four letters TARA, main colour #F2A541."

Or run the script yourself. It needs only Python 3.

```sh
python3 skills/hex/scripts/hex.py init > decisions.json
python3 skills/hex/scripts/hex.py cast decisions.json --out ./brand-design-system
```

Then open `sampler.html` and `hex-sheet.html` in the output folder.

## What you get

- Tokens as JSON and CSS, with the fonts self-hosted.
- Component previews, a brand guide and a hex sheet.
- A ready skill for the new system.
- A contrast table. HEX says which values it derived, and why.

## Files

| File | What it holds |
| --- | --- |
| [SKILL.md](SKILL.md) | The steps the agent follows |
| [scripts/hex.py](scripts/hex.py) | The fork maker |
| [base/](base) | A copy of FDS. Edit `skills/fds`, then run `sh tools/sync-base.sh` |

A worked example lives in [examples/tara](https://github.com/arbx10/ffs/tree/main/examples/tara).

## Limits

- HEX never overwrites a folder unless you ask it to.
- It checks contrast only. A fork is not legal clearance for a name or a colour.
