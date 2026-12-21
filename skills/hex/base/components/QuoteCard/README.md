# QuoteCard

A pull quote: bold words, a short `rule` bar, then the speaker.

**You provide:**

- the exact words, in curly quotes, with an ellipsis (…) where you cut them
- the speaker's name and handle: "Sample Speaker, @samplehandle"
- the source, in the slide's caption or notes

**Use it** when an outsider says it better than we can. One per slide, with no screenshot inside it.

| Surface | Ground and border | Padding and gap | Words | Bar | Speaker |
| --- | --- | --- | --- | --- | --- |
| Deck | `surface`, 2px `line`, `radius-slide` | 36px 40px, gap 16px | bold 38 to 40px in `ink`, line height 1.25 | 96 by 6px `rule` | 26px in `text` |
| Phone | `surface`, 2px `line`, `radius-phone` | 40px, gap 18px | bold 56px in `ink`, line height 1.2 | 120 by 6px `rule` | `phone-small` in `text` |
| Web | no card | gap 0.6rem | 1.5rem bold in `ink`, line height 1.3 | 3rem by 4px `rule` | `web-small` in `muted` |

- Do quote word for word, spelling and capitals included. A name stays as the speaker wrote it.
- Don't add quote-mark graphics, italics or a photo.
- Don't attribute words to a real person that they did not say.
