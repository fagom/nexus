## Search is a motion

`/foo` followed by Enter moves the cursor to the next `foo`. Because it moves the cursor, it works as the target of an operator: `d/foo` deletes up to the next `foo`. `n` repeats in the same direction, `N` in the other, `*` searches for the word under the cursor and `#` searches backwards for it.

## Replace

`:s/old/new/` changes the first match on the current line. A **range** in front chooses the lines (`%` is all of them, `2,5` is lines two to five), and **flags** at the end change how it works: `g` all matches on a line, `i` ignore case, `c` confirm each one.

## Patterns

Patterns are regular expressions with Vim's own syntax. With `\v` at the start, `( ) + | ?` mean what they mean in most languages. `\<` and `\>` match the start and end of a word.
