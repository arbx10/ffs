# PlanColumn

One plan column: a top rule, a bold date and one line of text.

**You provide:**

- the date, as 15 Apr 2030, or a word for an open step: "Then"
- the step, in a few words, no full stop: "Invite-only soft launch"
- which column is the public launch. Its rule is the slide's one gold accent.

**Use it** in a row of four or five, oldest first. Every dated column takes a `rule` top rule. The public launch takes `accent`. The open last column, "Then", takes `line`.

| Surface | Layout | Rule | Date | Text |
| --- | --- | --- | --- | --- |
| Deck | row, gap 32px; each column gap 20px, padding 32px above | 8px `rule`; `accent` for the public launch; `line` for "Then" | bold 44px in `ink`, line height 1.15 | 32px in `text`, line height 1.35 |
| Phone | one column, gap 44px; each step gap 12px, padding 22px above | 8px, the same colours | bold 80px in `ink`, line height 1.05 | `phone-body` in `text` |
| Web | one list; each item gap 0.15rem, padding 0.75rem above and 1rem below | 4px, the same colours | bold 1.5rem in `ink`, tabular figures | `web-body` in `text` |

- Do keep the text to one line on a slide, two at most.
- Don't add arrows, chevrons or a connecting line. The rules and the order carry it.
- Don't make two rules gold. Only the public launch is the accent.
