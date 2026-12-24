---
name: fds
description: Forever Design System (FDS), an open base design system with colour, type, spacing and radius tokens plus ten slide and page components. Use it whenever someone needs a design system to start from, wants tokens or components for slides, phone pages, web pages or A4 documents, asks to fork or rebrand a design system, or mentions FDS or the Forever Design System. Pair it with HEX to cast a fork in a new brand's colours.
license: MIT
---

# FDS: the Forever Design System

FDS is a small, complete design system. Forks start from it.

## Before you build anything

1. Read `tokens.json`. It is the source of truth.
2. Read `README.md` in this folder for the rules.
3. Never type a colour, font or size from memory. Read the token.

A value typed from memory drifts. A value read from the file cannot.

## What you can do with it

- **Build in the base look.** Link `tokens.css`, then copy a component.
  For a file outside this folder, copy `tokens.css` and `assets/` beside it first.
- **Fork it for a brand.** Use the HEX skill. Do not edit tokens by hand.
- **Check contrast.** The HEX `check` command reads a whole `tokens.json`, not two loose colours.

HEX is a sister skill: <https://github.com/arbx10/ffs/tree/main/skills/hex>.
If it is not installed, say so and give that link.

## Components

| Component | Use it for |
| --- | --- |
| Band | The one line a slide must land |
| Card | Parallel items: three numbers, three steps |
| Chip | A small tag on a chart or board |
| Eyebrow | The label above every title |
| Footer | Logo, recipient and contact line |
| PaperCard | A press headline on white paper |
| PlanColumn | Dated steps in a row |
| QuoteCard | A pull quote with its speaker |
| RankChart | A ranked list with placeholder rows |
| Stat | A big count under a rule |

Each folder under `components/` has a guide and a preview. Read the guide before you copy.

## Rules that keep work safe

- Text pairs must pass 4.5 to 1. Large text may pass at 3 to 1. Under that, no text at all.
- The base has known contrast failures. `README.md` lists them. Never hide them.
- Spend the accent once per slide. If a slide has a band, its label takes the accent. Every stat rule then stays `rule`. The sampler shows every part at once, so it is not a model slide.
- Give a fork its own name and its own marks.

## If a token is missing

Say so. Do not invent one. Add it to a fork through HEX `constants`.
To change a token that exists, use HEX `overrides`. Name the setting in your reply.
