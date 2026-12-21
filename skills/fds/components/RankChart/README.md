# RankChart

The concept chart card: five ranked rows of placeholders, with rank one in gold.

**You provide:**

- the card title: "This week’s top five"
- the chip: the category, "Sample"
- the caption under the card: "Concept view. Sample data only."

**Use it** to show the product before the product exists. The rows hold no real posts, so nothing is a claim. Rank one is the slide's one gold accent: number, star and bar. The other stars are `sky`, the other bars `rule`. On a white page the number stays `ink`; gold is never text on white. The star is the drawn path from `assets/star.svg`, inline, filled by CSS.

| Surface | Card | Header | Row | Placeholders | Score |
| --- | --- | --- | --- | --- | --- |
| Deck | `surface`, 2px `line`, `radius-slide`, 28px 32px, gap 14px | title bold 30px in `ink`; a Chip | gap 20px, padding 6px 0; rank bold 30px in `ink`, 40px wide, right aligned | 48px disc #2E4A72; lines 16px #9FB3C8 and 12px #243F66, 180 and 300px wide, each row 6 and 18px shorter | 30px star; bar 16px tall, pill, 200, 168, 140, 112 and 88px wide, in a 260px cell |
| Phone | `surface`, 2px `line`, `radius-phone`, 40px 36px, gap 30px | title bold 44px in `ink`; a Chip | gap 18px; rank bold 40px in `ink`, 44px wide | 64px disc #2E4A72; lines 20px #9FB3C8 and 14px #243F66, 220 and 320px wide, each row 10 and 20px shorter | 32px star; bar 16px tall, pill, 170, 140, 115, 92 and 72px wide, in a 230px cell |
| Web | `surface`, 1px `line`, `radius-web`, 1.1rem 1.1rem 1rem | title bold `web-body` in `ink`; a Chip | grid 1.25rem, 2rem, 1fr, 30 percent; gap 0.6rem | 2rem disc in `line`; lines 0.5rem tall, `muted` at 0.55 and `line`, 70 and 90 percent, each row 4 and 6 points shorter | no star; bar 0.5rem tall in `rule`, 100 percent, each row 14 points shorter |

The caption sits under the card, in `muted`. It is `deck-caption` on slides, `phone-small` on phone pages and `web-small` on the web. The preview sets the two deck greys to `line`, so both themes read.

- Do keep the rows to five, and the placeholders grey. Any text would read as a real post.
- Don't put a real handle, avatar or joke in a row before launch.
- Don't make a second bar gold. One gold row means one winner.
