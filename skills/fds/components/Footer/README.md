# Footer

The logo, the recipient and the contact line, at every page's foot.

**You provide:** the recipient, word for word, as they confirmed it. For example: "Prepared for Sample Reader, Sample Company". The contact line is yours. Keep it the same on every page.

**Use it** on every slide and page except the cover. Use the light logo on dark grounds and the dark logo on light grounds.

| Surface | Place | Logo | Text |
| --- | --- | --- | --- |
| Deck | 128px from each side, 52px from the bottom, 48px tall, logo left, text right | 48px | one line, `deck-caption` in `muted`: "Prepared for [Name]. [contact line]" |
| Phone | 72px from each side, 48px from the bottom, gap 20px | 48px | two lines, `phone-small` in `muted`: "Prepared for [Name]." then the contact line |
| Web | below the last section, a 1px `line` above | none: the sticky bar carries it | `web-small` in `muted`; the email and number each get a Copy button |

- Do set the text in `ink` when people must read it. `muted` is about 1.6:1 on `page-bg`.
- Do keep slide content above y 922, clear of the footer.
- Don't put the footer on the cover. The cover carries the contact line.
- Don't shorten the recipient's name or firm.
