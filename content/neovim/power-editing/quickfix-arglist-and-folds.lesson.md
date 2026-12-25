---
title: The shopping list for your code
level: intermediate
minutes: 10
summary: "40 places in 12 files. Without a list you run around and forget three. The quickfix list is the list: from a search, from the compiler, from the tests. You walk through it, or you say \"do this at every place\". Plus folds, for seeing the shape of a long file."
outcomes:
  - Search a project and walk through the hits
  - Change all places at once
  - Turn errors from build and test into a list
  - Fold code
key_points:
  - ":grep fills the list, ]q and [q walk through it."
  - ":cdo does something at every entry, :cfdo once per file."
  - ":update writes only if something's changed."
  - Build and test errors belong in this list too.
  - Folds hide, they delete nothing.
references:
  - {kind: docs, title: "Quickfix", url: "https://neovim.io/doc/user/quickfix/", source: Neovim, minutes: 25, why: "All commands, plus :make and how errors are recognised."}
  - {kind: docs, title: "Folding", url: "https://neovim.io/doc/user/fold/", source: Neovim, minutes: 12, why: "Six ways of folding and the keys beginning with z."}
  - {kind: docs, title: "Making big changes", url: "https://neovim.io/doc/user/usr_10/", source: Neovim, minutes: 15, why: "The way from one place to many files."}
interview:
  - q: How do you change something in many files in Neovim?
    level: intermediate
    a: "I fill the quickfix list with a search, :grep oldName, look at the hits with :copen, throw out what doesn't fit, and then :cdo s/oldName/newName/g followed by update. For renaming in code, the language server is better, since it knows meanings. And everything's committed beforehand, so that git diff shows what's happened."
  - q: What's the difference between cdo and cfdo?
    level: intermediate
    a: "cdo runs the command at every entry of the list, cfdo once per file. For a substitution with percent, so in the whole file, cfdo is enough, with cdo it'd be done once per hit and then complain about not finding anything."
---
You need 40 things from 12 shops. Without a list you walk around, forget three, and go to the same shop twice.

With a list: go there, cross off, next one. That's the **quickfix list**: a list of places in files. Whatever filled it.

:::slides
title: From many sources, one list
nodes:
  g: search 0,0 Search
  m: tool 0,1.6 Compiler, linter
  t: lock 0,3.2 Tests
  q: queue 6,1.6 Quickfix list | file, line, text
  w: doc 12,0.4 Walk through
  d: gpu 12,2.8 Change all
frames:
  - title: "Fill"
    text: "`:grep price` searches the project (with ripgrep, if it's installed). `:make` runs the build and collects the errors."
    links: ["g ~> q", "m ~> q", "t ~> q"]
    hot: [q]
  - title: "Walk through"
    text: "`]q` next, `[q` previous (built in since 0.11). `:copen` shows the list in a window, Enter jumps there."
    links: ["g -> q", "m -> q", "t -> q", "q ~> w"]
    hot: [w]
  - title: "Or: all at once"
    text: "`:cdo` and a command."
    links: ["g -> q", "m -> q", "t -> q", "q ~> d"]
    hot: [d]
:::

## One change, 12 files

:::order
prompt: "Rename `cost` to `price` throughout the project"
items:
  - "`git status`: everything committed?"
  - "`:grep '\\bcost\\b'`"
  - "`:copen`: look. Is there anything in it that doesn't belong?"
  - "`:cfdo %s/\\<cost\\>/price/ge | update`"
  - "`git diff`: read it"
  - "Run the tests"
why: "The `e` in the flags: no error if there's nothing in a file. `update` saves only if something changed."
:::

:::quiz
questions:
  - q: "Three of the 40 hits are in the CHANGELOG and shouldn't be changed. How do you get them out?"
    options: ["Not possible, all or nothing", "Delete the file", "Search 37 times", ":packadd cfilter, then :Cfilter! CHANGELOG"]
    answer: 4
    why: "`cfilter` is supplied with it. With `!` = everything except. Without it: only these."
  - q: "`:cdo` or `:cfdo` for `s/a/b/` **without** `%`?"
    options: [":cfdo", "Both the same", ":cdo: it goes to every place, and the command applies to this line", "Neither"]
    answer: 3
    why: "`:cfdo` only goes to one place per file. It fits with `%s`."
:::

You can also use a macro: `:cdo normal @a`.

:::compare
title: Three lists
tabs:
  - label: Quickfix
    text: |
      One for the whole editor. `:grep`, `:make`, `:copen`, `]q`.
  - label: Location list
    text: |
      One per **window**. The same with `l` instead of `c`: `:lgrep`, `:lopen`, `]l`. For something on the side, without disturbing the large list.
  - label: Argument list
    text: |
      A list of **files**, not of places. `:args src/*.py`, then `:argdo %s/a/b/ge | update`.
:::

## From the build straight to the error

`:make` runs what's in `makeprg` and puts errors in the list. For Python tests, for instance:

`:set makeprg=pytest\ -q\ --tb=line`

`:make`, and you're standing at the first line that failed. Correct, `:make`, `]q`. Your hands never leave the keyboard, and you don't copy a single line number.

Also useful: `:lua vim.diagnostic.setqflist()` puts everything the language server has to complain about in the list. And `:cexpr system('my-tool')` reads in the output of any program. If it prints `file:line: text`, it fits.

:::cards
title: Worth remembering
items:
  - {front: "`:colder`, `:cnewer`", back: "Back to the previous list. It remembers the last ten."}
  - {front: "`gf`, `gF`", back: "Open the file under the cursor, `gF` also at the line number."}
  - {front: "From the picker", back: "In Telescope or fzf-lua, a key sends the hits to the quickfix list. So: find quickly, then work through thoroughly."}
  - {front: "`:cq`", back: "Not a list command: quit with an error code. For cancelling a Git commit."}
:::

## Folds: seeing the shape

A file with 900 lines. You want to know: what's in it at all?

`zM` folds **everything**. You see 30 headings. `za` opens the one on which you're standing. `zR` everything open again.

:::sort
prompt: "Which key?"
buckets: [za, zM, zR]
items:
  - {text: "Get an overview", into: zM, why: "**M**ore folds."}
  - {text: "Look into this one function", into: za, why: "Opens and closes."}
  - {text: "Enough, show me everything", into: zR, why: "**R**educe."}
:::

By default you've got to fold by hand. With tree-sitter it works by structure:

```lua
vim.o.foldmethod = 'expr'
vim.o.foldexpr = 'v:lua.vim.treesitter.foldexpr()'
vim.o.foldlevelstart = 99      -- everything open at the beginning
```

:::note
kind: insight
title: The list is the plan
text: "A list of places is a unit of work: you can see how much there is, where you are, and when you're finished. It fits well with agents too: \"these 40 places, please\" is a more precise task than \"tidy up the prices\". And afterwards, you go through the changed files in the same list."
:::

:::video
youtube_id: wOdL2T4hANk
title: "Quickfix can do so much!"
channel: TJ DeVries
minutes: 7
why: "Fill, filter, change, in one go."
:::

:::think
prompt: |
  A function `send(user, text)` is to become `send(user, text, urgent=False)`, and at some of the 60 places `urgent=True` has to be added, depending on the context. Language server, `:cdo`, macro or agent: how do you go about it so that no place is forgotten and none's wrong?
answer: |
  First divide it: the **mechanical** and the **judgement**.

  Mechanical isn't anything at all, if you're clever: with a default value `urgent=False` all 60 places are right without being touched. Only the signature changes. So don't do 60 changes if one's enough.

  The judgement: which of them are urgent? No tool can do that with a pattern. For this, the list is ideal:

  1. `grr` on the function name (references via the language server) puts all calls in the list. Better than `:grep send`, which also finds `resend` and comments.
  2. Walk through with `]q`. At each: urgent? If yes: `f)`, `i, urgent=True`, `Esc`. From the second on, let the **dot** help: if the search or jump places you on the bracket, `.` is enough.
  3. The list tells you "17 of 60". You can't forget any.

  An agent could make the preselection: "Go through the 60 places and list those that look urgent, with a reason, don't change anything." You then read 12 reasons instead of 60 places. But the decision is yours, since only you know that the payment reminders **aren't** urgent although they sound like it.

  Afterwards a cross-check with `:grep 'urgent=True'`: are these really all, and only these?

  And if on the way you notice that it's always urgent when `user.is_admin`: then it doesn't belong at 60 places at all but in the function.
:::
