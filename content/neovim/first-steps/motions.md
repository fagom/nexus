## Moving is most of the work

You spend more time moving to the place you want than changing it, so motions are the core of the editor. Each motion is a short key sequence that moves the cursor to a well-defined place.

## Families

- **Characters and lines:** `h j k l`, `0` (column one), `^` (first non-blank), `$` (end of line).
- **Words:** `w` next word start, `b` previous word start, `e` word end. Capital letters use space-separated WORDS.
- **Find on the line:** `f{c}` lands on a character, `t{c}` lands before it, `;` and `,` repeat.
- **Larger structure:** `{` and `}` for paragraphs, `gg` and `G` for the ends of the file, `%` for a matching bracket.

## Counts

Put a number first and the motion repeats: `3w` is three words, `10j` is ten lines down.
