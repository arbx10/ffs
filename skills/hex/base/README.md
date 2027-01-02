# Forever Design System

> Made for India, the USA, the UK, the EU, Singapore and Canada only. We do not offer it for use in any other place. We do not offer it for use in Quebec. This notice does not change the MIT licence.

Short name: FDS. It is the base design system behind FAVSTAR.

Fork it to make your own. The HEX skill does that in one command.

## What is in the box

| File | What it holds |
| --- | --- |
| `tokens.json` | Colour, type, spacing and radius tokens. The source of truth. |
| `tokens.css` | The same tokens as CSS variables and type classes. Generated. |
| `components/` | Ten components and a cover. Each has a preview you can open. |
| `sampler.html` | One page that shows the tokens in use. Generated. |
| `assets/` | Two placeholder marks, the star icon and the Ubuntu fonts. |

## Where the values come from

FDS merges two older FAVSTAR systems, named Classic and Brand.

- Classic is the look of the old FAVSTAR site. It was read from captures of 2012 and 2016.
- Brand is the 2026 system: navy, gold and large type.
- Where both define a role, the Classic value wins.
- Where only Brand defines a role, the Brand value stays.

Token notes say "From Classic" or "From Brand" for that reason.

## Principles

1. **Calm ground.** Pale grey page, white cards, dark grey text.
2. **One main colour.** `link` carries links, eyebrows and the hero.
3. **One accent, one job.** Spend `accent` once per slide: a save, or rank one.
4. **Draw the mark.** Use logo files. Never type a symbol in their place.
5. **Counts are the hero.** Big numbers sit under a rule, in tabular figures.

## Colour

- Paint grounds with `page-bg`, alias `bg`. Paint cards with `surface`.
- Set titles and body in `ink`, alias `text`. Set page headings in `heading`.
- Set links, eyebrows and step numbers in `link`.
- Set captions, handles and footers in `ink`. Keep `muted` for decoration, never for text.
- Draw rules, chart bars, chips and focus rings in `rule`.
- Spend `accent` once per slide: the top stat, rank one or the cover rule. A band label comes first if there is one.
- Put text on the accent in `on-accent`. Never set accent text on white.
- Paint the cover and the closing slide in `hero`. Set their text in `surface`.
- Paint callout bands in `band`, label in `band-label`, text in `band-text`.
- A press clipping keeps its white `paper` with `paper-ink`, `paper-text` and `paper-label`.

### Contrast warnings

Classic colours win, so some Classic failures carry over. They are kept and flagged.

- `link` on `surface` is about 3.2 to 1. It fails 4.5 to 1 for body text.
- `link` on `page-bg` is lower still. Set eyebrows on `surface`, at 24px or larger.
- `muted` is about 2.1 to 1 on `surface`. It is 1.6 to 1 on `page-bg`. Use it for decoration only, never for text.
- `heading` is about 4.4 to 1 on `page-bg`. Use it there at 24px or larger.
- White on `hero` is about 3.2 to 1. Hero text must be 24px or larger.

A fork can fix these. HEX derives a `link` that passes, and adds `on-hero`.

## Type

- Set interface and slide text in `sans`, which is Ubuntu.
- Set quoted posts in `tweet`, which is Lato.
- `display` (Yanone Kaffeesatz) is loaded by Classic. Its use is unverified, so avoid it.
- Set button labels in `system`, Helvetica Neue.
- Slides: one `deck-title`, then `deck-lead`. Nothing under 24px.
- Phone pages: `phone-title`, `phone-body`, `phone-small`. Nothing under 40px on 1080px.
- Web: `web-title`, `web-body`, `web-small`, `web-label`, in one 40rem column.
- A4: `doc-title` at 20 pt, `doc-head` at 10.5 pt, `doc-body` at 10 pt.
- Eyebrows go upper case with letter spacing. A label holding a date stays in sentence case.

## Logo and marks

- FDS ships two placeholder marks. Replace them with your own.
- Use the dark mark on light grounds. Use the light mark on dark grounds.
- Keep clear space of half the mark's width on every side.
- Footers set the mark at 44 to 48px.
- Never recolour, outline, rotate or shadow a mark.
- `star.svg` means a save or rank one. It is not a logo.

## Layout

- **Slides, 1920 by 1080.** Pad 128px. Eyebrow, title, lead, content, footer. Content ends above y 922.
- **Phone, 1080 by 1920.** Pad 72px sides, 104px top, 232px bottom.
- **Web.** One 640px column with a 16px minimum gutter.
- **A4.** White paper. Title over a 2 pt `accent` rule. Dark mark top right.
- Cards, bands and photos use `radius-slide`, `radius-phone` or `radius-web`, all 6px.
- Every slide and page except the cover carries the footer.

## Components

Ten components: Band, Card, Chip, Eyebrow, Footer, PaperCard, PlanColumn, QuoteCard, RankChart and Stat.
Cover is the title card for the system itself.

Each folder holds a guide and a preview. Open a preview in a browser to see it.
The guides were written for a navy theme. Read "navy ground" in them as `page-bg` here.

## Known gaps

- `hero` is flat. The old gradient stops were never measured.
- `accent-orange` is unverified. Do not use it yet.
- The use of `display` is unverified.
- Ubuntu ships in assets/fonts, unmodified, under the Ubuntu Font Licence 1.0. Copyright 2011 Canonical Ltd.
- No page calls Google Fonts. Lato and Yanone Kaffeesatz are not bundled.

## Licence

MIT. See the licence file.
