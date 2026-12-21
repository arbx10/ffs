# Stat

A big count under a rule, with a one-line label beneath.

**You provide:**

- the count as it should read: "About 43,000", "50M+"
- a one-line label
- the source, in the slide's caption or notes. Never a figure without one.

**Use it** for the numbers a slide argues from. Set two to four in a row. The first stat's rule may be `accent`, as the slide's one gold accent. Every other rule is `rule`.

| Surface | Rule | Space above the count | Count | Label |
| --- | --- | --- | --- | --- |
| Deck | 6px | 14px | `deck-number` in `ink`, tabular figures | `deck-body` in `text` |
| Phone | 8px | 18px, gap 10px | bold, in `ink` | `phone-body` in `text` |
| Web | 4px | 0.75rem | 2.5rem bold in `ink`, tabular figures | `web-body` in `text` |

- Do round in words: "About 300 million", not 298,431,077.
- Do keep units in the count ("50M+") and context in the label.
- Don't colour the count. On white the gold rule is decoration only (1.8:1). The count carries the meaning.
