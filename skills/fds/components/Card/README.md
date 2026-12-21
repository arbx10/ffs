# Card

A block on `surface` holding a short title and a short body.

**You provide:** a title of two to four words. Add a body of one or two short sentences. Cards in a row share one height.

**Use it** for parallel items: three numbers, three steps, two options. Set two to four in a row. Cards lift by colour, never by shadow.

| Surface | Ground and border | Top rule (in a row) | Padding | Type |
| --- | --- | --- | --- | --- |
| Deck | `surface`, 2px `line`, `radius-slide` | 8px `rule` | 32px 36px, gap 14px | title bold 36px in `ink`; body `deck-body` in `text` |
| Phone | `surface`, 2px `line`, `radius-phone` | 8px `rule` | 36px 40px, gap 14px | title bold `phone-body` in `ink`; body `phone-body` in `text` |
| Web | `surface`, 1px `line`, `radius-web` | none | 1.1rem 1.2rem, gap 0.5rem | title 1.25rem bold in `ink`; body `web-body` in `text` |

- Do keep every card in a row the same kind of thing.
- Don't add a coloured left border, a shadow or an icon.
- Don't make a card's top rule gold. Gold in a card row belongs to a stat.
