# PaperCard

A press clipping on its own white paper: label, headline and byline.

**You provide:**

- the label: the outlet and the date, "The Daily Sample, 17 Aug 2030". A date keeps sentence case.
- the headline, word for word, capitals as printed
- the byline: "by A. Writer"
- the source link, in the slide's notes

**Use it** when a headline makes the point and a screenshot would not read. The paper stays white in every theme, as print does. One per slide, beside a quote card or alone.

| Surface | Ground and border | Padding and gap | Label | Headline | Byline |
| --- | --- | --- | --- | --- | --- |
| Deck | `paper`, 2px `line`, `radius-slide` | 32px 40px, gap 12px | 24px, 3px spacing, in `paper-label` | bold 44px in `paper-ink`, line height 1.15 | 26px in `paper-text` |
| Phone | `paper`, 2px `line`, `radius-phone` | 40px, gap 18px | `phone-small` with 3px spacing, in `paper-label` | bold 64px in `paper-ink`, line height 1.12 | `phone-small` in `paper-text` |
| Web | `paper`, 1px `line`, 12px radius | 1.25rem 1.35rem, gap 0.4rem | 0.8125rem, 0.14em spacing, in `paper-label` | bold 1.5rem in `paper-ink`, line height 1.2 | 0.9375rem in `paper-text` |

- Do quote the headline exactly, capitals as printed.
- Don't paint the paper with `surface` or `bg`. The paper does not follow the theme.
- Don't set the headline in `ink` or gold. Its inks are fixed: `paper-ink` (#111111) and `paper-text` (#33435A).
