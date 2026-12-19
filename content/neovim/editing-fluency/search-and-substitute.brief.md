### What this is about
Finding text with `/` and `*`, and replacing text with `:substitute`. You write the real Ex commands as key strings (ending in `<CR>`) and check the resulting buffer.

### What you need to know
- `/pat<CR>` searches forward, `n` and `N` repeat, `*` searches for the word under the cursor.
- `:%s/old/new/g` replaces in the whole file. `%` is the range, `g` replaces every match on a line.
- `\<` and `\>` match word boundaries. `\v` before a pattern makes `( ) + | ?` special without backslashes.
- `\1` and `\2` in the replacement insert captured groups; `\u` upper-cases the next character.

### What you'll do
Run the cells to search, change case sensitivity and compare `:s` with and without `g`. Then do the tasks: rename a variable without touching similar names, swap two captured words, and convert snake_case to camelCase.

## Task 1
Write `keys()` returning a substitute that renames `count` to `total` on every line, but not `counter`, `recount` or `counting`. End with `<CR>`.

## Task 2
Write `keys()` returning a substitute that changes each line like `Rao, Asha` into `Asha Rao`, leaving lines without a comma alone. End with `<CR>`.

## Task 3
Write `keys()` returning a substitute for the **current line** that turns every snake_case name, such as `get_user_name`, into camelCase (`getUserName`). End with `<CR>`.
