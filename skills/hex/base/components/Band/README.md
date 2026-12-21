# Band

A callout strip: a bold gold label, then one line of text.

**You provide:**

- the label: a few words, no full stop. A date keeps sentence case: "Day 100: 10 Apr 2030".
- the text: one or two short sentences.

**Use it** for the one line a slide must land. That may be a target, a date or an ask. One band per slide. Its label is the slide's one gold accent. Nothing else on that slide is gold.

| Surface | Layout | Ground and border | Padding | Type |
| --- | --- | --- | --- | --- |
| Deck | row, gap 24px, centred | `band`, 2px `band-line`, `radius-slide` | 24px 40px | label bold `deck-body` in `band-label`, no wrap; text `deck-body` in `band-text` |
| Phone | column, gap 8px | `band`, 2px `band-line`, `radius-phone` | 30px 36px | label bold `phone-body` in `band-label`; text `phone-body` in `band-text` |
| Web | column, gap 0.25rem | `band`, 1px `band-line`, `radius-web` | 1.1rem 1.25rem | label bold in `band-label`; text `web-body` in `band-text` |

- Do keep the text to one line on a slide.
- Don't stack two bands, add an icon, or put a table inside.
- Don't make the label blue. The band is where the gold goes.
