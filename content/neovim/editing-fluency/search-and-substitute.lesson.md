---
title: Find, and replace with sense
level: beginner
minutes: 10
summary: "\"Replace man by woman everywhere\", and out of \"manager\" comes \"womanager\". Replacing's easy, replacing the right thing isn't. With the preview in Neovim you see every hit before you press Enter, and with two small characters, managers stay managers."
outcomes:
  - Search as a movement
  - Read and write a substitute command
  - Limit it to whole words and lines
  - Use parts of what was found
key_points:
  - "/ searches, n goes on, * takes the word under the cursor."
  - "Range, s, old, new, flags. :%s/old/new/g."
  - "\\< and \\> are the edges of a word."
  - The preview shows the result while you type.
  - "c asks each time."
references:
  - {kind: docs, title: "Pattern", url: "https://neovim.io/doc/user/pattern/", source: Neovim, minutes: 25, why: "Everything about patterns. Read \"very magic\" and the overview table."}
  - {kind: docs, title: "Substitute", url: "https://neovim.io/doc/user/change/", source: Neovim, minutes: 12, why: "All flags, and what may stand on the right-hand side."}
  - {kind: docs, title: "Making big changes", url: "https://neovim.io/doc/user/usr_10/", source: Neovim, minutes: 15, why: "Replacing, macros and :global in connection."}
interview:
  - q: How do you rename a variable in one file safely?
    level: beginner
    a: "With a language server through a rename, because it knows which occurrences mean the same variable. Without one, with * on the word and then :%s//new/gc, the empty pattern takes the last search, that already contains the word boundaries, and c asks each time."
  - q: "What does :%s/\\v(\\w+), (\\w+)/\\2 \\1/ do?"
    level: intermediate
    a: "It swaps two words separated by a comma, so Rao, Asha becomes Asha Rao. The v at the beginning switches on very magic, so brackets group without a backslash. Backslash 1 and 2 are the captured groups. Without the g flag only the first hit in each line."
---
An editor's supposed to replace "man" with "woman" in a text. A minute later it says "the womanager" and "womandatory".

Finding is easy. Finding **the right thing** is the art.

## Searching is a movement

`/` and some text, Enter. The cursor's there. `n` to the next, `N` back.

:::cards
title: Searching without typing
items:
  - {front: "`*`", back: "Searches for the word the cursor's on. As a **whole** word."}
  - {front: "`#`", back: "The same, backwards."}
  - {front: "`?text`", back: "Backwards."}
  - {front: "`:noh`", back: "Switches off the coloured highlighting. (`Ctrl-l` also does it.)"}
:::

And since it's a movement, it's also a noun: `d/end` and Enter deletes up to the next "end". `c/)` … up to the bracket, across several lines too.

Upper or lower case: with `:set ignorecase smartcase`, `/error` finds all variants, but `/Error` only this one. Hardly anybody wants anything else.

If you don't want to leave your place: `*` and then `Ctrl-o` brings you back, and the hits stay coloured. A quick look at "where's this used?" without going anywhere.

## The substitute command

```text
:%s/old/new/g
```

:::slides
title: Taken apart
nodes:
  r: panel 0,1.4 % | where?
  s: tool 4,1.4 s | substitute
  o: doc 8,1.4 old | pattern
  n: doc 12,1.4 new | replacement
  f: lock 16,1.4 g | how?
frames:
  - title: "Where?"
    text: "`%` = the whole file. Without anything: only this line. `10,20` = these lines. After a selection `'<,'>` appears by itself."
    hot: [r]
    links: ["r -> s", "s -> o", "o -> n", "n -> f"]
  - title: "What?"
    text: "A pattern (regular expression)."
    hot: [o]
    links: ["r -> s", "s -> o", "o -> n", "n -> f"]
  - title: "By what?"
    text: "Text, or parts of what's been found."
    hot: [n]
    links: ["r -> s", "s -> o", "o -> n", "n -> f"]
  - title: "How?"
    text: "`g` = every hit in the line (without it only the first!). `c` = ask each time. `i` = ignore case."
    hot: [f]
    links: ["r -> s", "s -> o", "o -> n", "n -> f"]
:::

**Neovim shows a preview while you type** (`inccommand`, switched on by default). You see "womanager" *before* you press Enter. That's the best insurance.

:::quiz
questions:
  - q: "`:%s/red/blue/` in the line `red shirt, red shoes`. What comes out?"
    options: ["blue shirt, blue shoes", "blue shirt, red shoes", "An error", "red shirt, blue shoes"]
    answer: 2
    why: "Without `g` only the first hit per line."
  - q: "How do you replace `man`, but not in `manager`?"
    options: [":%s/\\<man\\>/woman/g", "Not possible", ":%s/man /woman /g", "With i"]
    answer: 1
    why: "`\\<` and `\\>` are the edges of a word. The variant with the space misses \"man,\" and \"man.\""
:::

A nice short form: `*` on the word (searches for it with word edges), then `:%s//new/g`. **An empty pattern means: the last search.** So first look with `n` whether the hits are right, then replace.

## Using parts of it

:::compare
title: Three examples
tabs:
  - label: Put something around it
    text: |
      `&` on the right is everything that was found.

      `:%s/\d\+/[&]/g`

      `room 12` → `room [12]`
  - label: Swap
    text: |
      Brackets remember, `\1` and `\2` take it out again.

      `:%s/\v(\w+), (\w+)/\2 \1/`

      `Rao, Asha` → `Asha Rao`
  - label: Calculate
    text: |
      `\=` calculates an expression.

      `:%s/\d\+/\=submatch(0)*2/g`

      `tea 20` → `tea 40`
:::

**Why the `\v`?** In Vim, brackets and `+` are ordinary characters, unless there's a backslash in front. `\v` ("very magic") turns it round, and patterns look roughly like in other languages. Make a habit of beginning with `\v` as soon as it's more than plain text.

:::sort
prompt: "In Vim without \\v: special or ordinary?"
buckets: [special, ordinary]
items:
  - {text: "`.`", into: special, why: "Any character. For a real dot `\\.`"}
  - {text: "`*`", into: special, why: "As often as you like."}
  - {text: "`+`", into: ordinary, why: "`\\+` or with `\\v`."}
  - {text: "`(`", into: ordinary, why: "`\\(` or with `\\v`. That trips everybody up."}
:::

:::cards
title: Pieces of patterns for every day
items:
  - {front: "`\\d`, `\\w`, `\\s`", back: "Digit, letter or digit, space or tab. With `+` after it (and `\\v`): one or more."}
  - {front: "`^` and `$`", back: "Beginning and end of the line. `:%s/\\s\\+$//` removes spaces at the end."}
  - {front: "`.{-}`", back: "As **few** characters as possible (with `\\v`). What's written `.*?` elsewhere."}
  - {front: "`\\zs` and `\\ze`", back: "\"The hit begins here\", \"ends here\". `/price: \\zs\\d\\+` finds the number, but only after \"price: \"."}
:::

If there are many slashes in it, take a different separator: `:%s#/usr/local#/opt#g`.

:::order
prompt: "Replace without regret"
items:
  - "Search first: `/` and the pattern"
  - "`n` a few times: are these the right ones?"
  - "`:%s//new/gc`: with asking"
  - "`y`, `n`, `a` (all the rest), `q` (stop)"
  - "Wrong? `u` undoes everything at once"
why: "The whole substitute is one step for undo. So being brave costs nothing, as long as you look at the result before you save."
:::

:::note
kind: tip
title: Text or meaning?
text: "`:s` replaces **characters**. It doesn't know that `count` in one function is a different variable from the one in the other. For renaming in code, `grn` (rename through the language server) is better. `:s` is for everything that isn't code, or for which there isn't a server."
:::

:::video
youtube_id: nNj99hNHbQQ
title: "Vim Substitution Command"
channel: Jonkero
minutes: 4
why: "Ranges, flags and groups in four minutes."
:::

:::think
prompt: |
  In a file with 300 lines there are dates such as `24/12/2026`. They should become `2026-12-24`. Write the command. Then: what do you have to look at before you press Enter, and what could go wrong with it?
answer: |
  `:%s#\v(\d{2})/(\d{2})/(\d{4})#\3-\2-\1#g`

  - `#` as the separator, since there are slashes in the pattern.
  - `\v`, so that `( )` and `{ }` work without backslashes.
  - Three groups, put out in a different order.

  Look at it beforehand: the preview shows all hits. Scroll through it. You're looking for things that **aren't dates**, and for dates that were **not found**:

  - `4/7/2026` isn't matched because of `{2}`. With `{1,2}` it is, but then `2026-7-4` comes out, without leading zeros. For that `\=printf('%s-%02d-%02d', submatch(3), submatch(2), submatch(1))` on the right.
  - `12/24/2026`: American notation. It'd become `2026-24-12`, nonsense. And with `03/04/2026`, nobody can tell which is meant. **No pattern solves that**, only knowledge about where the file comes from. A quick check: `/\v\d{2}/(1[3-9]|2\d|3[01])/` finds all with a "month" above 12.
  - Paths such as `/logs/24/12/2026/` are matched too. Perhaps you want that, perhaps not.

  The command takes a minute. The question "is it the same format everywhere?" is the actual work. That's how it always is with replacing.
:::
