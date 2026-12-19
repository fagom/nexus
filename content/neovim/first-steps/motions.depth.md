## What a motion is, exactly

A motion is a command that computes a new cursor position from the current one. That sounds like a small thing, but it is the contract that makes the whole editor composable. Because every motion answers the same question ("where should the cursor go?"), any operator can take any motion as its argument, and text objects slot into the same place. When you learn `}` as a way of moving, you have also learned how to delete, change, copy, indent and format a paragraph, without learning anything else. Plugins use the same contract: a plugin that adds a new motion makes every existing operator work with it.

Motions have three **types**: exclusive, inclusive and linewise. The type controls what an operator does with the text between the start and end of the move. `dw` is exclusive and stops before the next word; `de` is inclusive and takes the last character of the word; `dj` is linewise and removes two whole lines. You can change a motion's type for one use by putting `v`, `V` or `Ctrl-v` between the operator and the motion: `dvj` makes `j` charwise, and `dVw` makes `w` linewise. This is rarely needed, but it explains puzzling results, and it is documented under `:help o_v`.

One special case catches people out. If an exclusive motion ends in column 1 of a later line, Neovim treats it as ending at the end of the previous line, and if the start was at or before the first non-blank it turns the motion linewise. It is the reason `d}` on a paragraph does not leave an awkward empty fragment behind. You do not need to memorise the rules in `:help exclusive`, but know that they exist and that they were written to make the common cases do the natural thing.

## Which motions are jumps

Neovim keeps a **jump list**, and only some motions add to it. The jump motions are `G`, `gg`, `%`, `(`, `)`, `{`, `}`, `H`, `M`, `L`, searches (`/`, `?`, `n`, `N`, `*`, `#`), mark jumps and a few others. `j`, `k`, `w`, `b`, `f` and `t` are *not* jumps, so they never fill the list. This is a deliberate split: small moves are cheap and forgettable, and big moves are the ones you may want to undo. `Ctrl-o` and `Ctrl-i` walk the list. A related list, the **change list** (`g;` and `g,`), records where you edited, which is the thing to use when you want to return to the last place you changed text.

## Decisions and trade-offs

**Many small motions versus one big one.** Typing `fx` costs two keys but needs you to look at the line and choose a character that is unique enough. Typing `w` three times costs three keys and needs no thought. A count (`3w`) is two keys and needs a quick count. The best choice depends on the cost of thinking about it, and with practice the thinking becomes automatic. The rule of thumb used in this course is to look for the motion with the *least thinking*, not the fewest keys, while you are learning, and to optimise for keys later.

**Relative line numbers.** `relativenumber` makes counts easy, because the distance is printed next to each line. The cost is that you lose the absolute number of the other lines. The common compromise is both options together: `number` and `relativenumber` show the real number on the current line and the distance on every other. Teams that review diffs by line number may prefer absolute numbers when screen-sharing.

**What a "word" is.** The `iskeyword` option controls which characters make up a word, and filetype plugins change it: in Lisp files a hyphen is a word character, so `w` treats `my-function` as one word, while in most other languages it does not. This is why the same `w` can seem to behave differently in different files. You can inspect it with `:set iskeyword?`, and change it for one filetype in a later lesson on configuration.

**Staying in the column.** Neovim keeps the cursor column when you jump lines (`nostartofline`). That is convenient for column-aligned work, and it is the reason `Gww` rather than `Gw` is the answer in this lesson's lab. If you move between Vim and Neovim, expect this difference.

## How it fails

The most common failure is **the wrong "word"**. Moving by `w` across `foo.bar(baz)` takes six stops, which feels like the editor is dragging its feet. The fix is to reach for `W`, or to use `f` and `t`. A second failure is **counting a motion that crosses a fold or a wrapped line**: `5j` moves five *buffer* lines, and a closed fold counts as one, so the cursor can land somewhere you did not expect. If you want screen lines for prose, use `gj` and `gk`, or map `j` and `k` to them when a count is not given. A third is **holding a key down**: the OS key-repeat rate becomes the bottleneck and you overshoot. A count removes the problem. And a fourth is a plain surprise from `%`: it jumps to the *next* bracket on the line if you are not on one, so it can take you past the one you meant. When `%` seems wrong, check where the cursor was.

Finally, remember that `f`, `t`, `;` and `,` remember only the **last** find. If you do a `/` search in between, `;` still repeats the earlier `f`, not the search, which is a different command (`n`). Mixing them up leads to a few wrong jumps before it becomes second nature.

## In production

In day-to-day work the habit that matters is **choosing a motion at the moment you decide where to go**, not afterwards. People who are fast in the editor are not typing faster; they spend less time repositioning. That shows in code review sessions, live debugging on a server, and pair programming, where a colleague watching your screen can follow each jump if you say it aloud. On a slow remote connection, fewer keystrokes also means less visible latency: a `5j` sent as two bytes arrives before `jjjjj` has finished echoing. In a shared repository, motions do not leave any trace, so there is nothing to agree with colleagues about. The only team-level artefact is consistency in how code is laid out: blank lines between logical blocks, so that `{` and `}` are useful, and short functions, so that `]]` style motions and `%` stay within one screen.

## Interview angles

A question about editor skills is usually a question about tooling fluency. Expect something like "how do you move around a large file?" and answer with the structure: small moves by word and character, jumps by search, paragraph and file position, and a record of where you have been with the jump list. If asked to edit live, narrate your motions briefly instead of repeating `j`. For a senior role, you might be asked how you would introduce a modal editor to a team: the honest answer is that you would not force it, but you would make sure the shared pieces (editorconfig, formatters, a documented dev container) work for every editor.
