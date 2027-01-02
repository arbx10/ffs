# Eyebrow

A small label in `link` above a title, upper case with letter spacing.

**You provide:** two to four words that name the slide: "The plan", "Why now". A label holding a date keeps sentence case. Write "Email, 05 Mar 2030", never "05 MAR 2030". On a split phone page, add the page count: "The product  1/2".

**Use it** as the first line of every slide, phone page and web section. One per slide. It names the topic; the title makes the point.

| Surface | Type | Letter spacing | Case | Colour |
| --- | --- | --- | --- | --- |
| Deck | `deck-label`: 24px, regular, line height 1.2 | 4px | upper, unless the label holds a date | `link` |
| Phone | bold 40px, line height 1.2 | 3px | upper, unless the label holds a date | `link` |
| Web | `web-label`: 0.875rem, bold, line height 1.3 | 0.14em | upper, unless the label holds a date | `link` |

- Do keep it short. It never wraps.
- Do set it on `surface`, at 24px or larger. In the base, `link` fails as text on `page-bg`.
- Do use `ink` for the smaller web label in the base. `link` fails there too.
- Don't type the capitals in. Set them with `text-transform`, so a date keeps its case.
- Don't set it in `rule` on navy, or in gold. It is a label, not an accent.
