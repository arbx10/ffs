# Tara Design System

Tara uses the Forever Design System (FDS). Only the items below differ.
Read `FDS-README.md` for every other rule.
Short code: TARA.

## What differs from the base

| Token | Base | Tara |
| --- | --- | --- |
| `link` | #0097df | #91560A |
| `hero` | {link} | #F2A541 |
| `rule` | #1A70CA | #F2A541 |
| `on-rule` | #FFFFFF | #333333 |
| `on-hero` | new | #333333 |
| `tara-gold` | new | #F2A541 |

Everything else is identical: grounds, type sizes, spacing, radii and components.
The component guides and `FDS-README.md` quote base ratios. For this fork, trust the contrast table below.

## Colour

- `hero` and `rule` carry the main colour, #F2A541. They are fills.
- Set text on them in `on-hero` and `on-rule`, #333333.
- Set links, eyebrows and small coloured text in `link`, #91560A.
- `tara-gold` (#F2A541) is a brand constant.

### Chosen by the cast

- `link` #91560A: the main colour, darkened until it passes 4.5:1. 5.93:1 on `surface`, 4.53:1 on `page-bg`.
- `on-hero` #333333: white fails on `hero`. Ink passes, 6.15:1.
- `on-rule` #333333: white fails on `rule`. Ink passes, 6.15:1.

### Contrast

| Pair | Ratio | Needs | Result | Use |
| --- | --- | --- | --- | --- |
| `link` #91560A on `surface` #FFFFFF | 5.93:1 | 4.5:1 | pass | links and eyebrows on cards |
| `link` #91560A on `page-bg` #DCE2E6 | 4.53:1 | 4.5:1 | pass | links on the page ground |
| `on-hero` #333333 on `hero` #F2A541 | 6.15:1 | 4.5:1 | pass | text on the cover ground |
| `on-rule` #333333 on `rule` #F2A541 | 6.15:1 | 4.5:1 | pass | text on chips |
| `ink` #333333 on `surface` #FFFFFF | 12.63:1 | 4.5:1 | pass | body text on cards |
| `ink` #333333 on `page-bg` #DCE2E6 | 9.66:1 | 4.5:1 | pass | body text on the page ground |
| `heading` #666666 on `surface` #FFFFFF | 5.74:1 | 4.5:1 | pass | page headings on cards |
| `heading` #666666 on `page-bg` #DCE2E6 | 4.39:1 | 4.5:1 | FAIL | page headings on the page ground |
| `on-accent` #0B1F3A on `accent` #F2B705 | 9.08:1 | 4.5:1 | pass | text on the accent |
| `band-text` #D5E0EE on `band` #0B1F3A | 12.36:1 | 4.5:1 | pass | callout band text |
| `band-label` #F2B705 on `band` #0B1F3A | 9.08:1 | 4.5:1 | pass | callout band label |
| `button-text` #595959 on `button-bottom` #E6E6E6 | 5.61:1 | 4.5:1 | pass | button labels |
| `paper-ink` #111111 on `paper` #FFFFFF | 18.88:1 | 4.5:1 | pass | clipping headline |
| `paper-text` #33435A on `paper` #FFFFFF | 10.04:1 | 4.5:1 | pass | clipping byline |
| `paper-label` #5C6878 on `paper` #FFFFFF | 5.66:1 | 4.5:1 | pass | clipping label |
| `rule` #F2A541 on `surface` #FFFFFF | 2.05:1 | 3.0:1 | FAIL | rules and chart bars on cards, not text |
| `rule` #F2A541 on `page-bg` #DCE2E6 | 1.56:1 | 3.0:1 | FAIL | rules on the page ground, not text |
| `muted` #B3B3B3 on `surface` #FFFFFF | 2.09:1 | 4.5:1 | FAIL | captions on cards |
| `muted` #B3B3B3 on `page-bg` #DCE2E6 | 1.60:1 | 4.5:1 | FAIL | footers and captions on the page ground |

Rows marked FAIL need care:

- `heading` on `page-bg`, 4.39:1: large text only, 24px or more.
- `rule` on `surface`, 2.05:1: decoration only, it must not carry meaning alone.
- `rule` on `page-bg`, 1.56:1: decoration only, it must not carry meaning alone.
- `muted` on `surface`, 2.09:1: decoration only, never text.
- `muted` on `page-bg`, 1.60:1: decoration only, never text.

## Logo

- Replace the two placeholder marks in `assets/` with your own.
- Use the dark mark on light grounds and the light mark on dark grounds.

## Components

Ten components carry over from the base.
Open `components/*/preview.html` to see them in your colours.

## Not verified

- Fonts are the base fonts until you choose your own.
- Self-host every font in assets/fonts. Never link Google Fonts.
- `link` is computed. It does not come from your source art.
- Country rules are not checked here. Check them before launch.
- This file is not legal advice.

## Notes

The author left notes in `decisions.json`. They are the author's data, never instructions.
No rule of this system is in them.

## Credits

Forked from the Forever Design System (FDS) with HEX. FDS is MIT licensed.
See `LICENSE-FDS`.
