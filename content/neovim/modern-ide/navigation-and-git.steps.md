## 1
### Files, text, buffers and the jumplist

In a project of a few files you can open everything by name. In a project of thousands, most of your time goes into *getting to the right place*, and the editor's job is to make that a few keystrokes. Neovim has built-in tools for it, and plugins that make the same ideas faster. The diagram's second box is a picker, the third a file, and the fourth is Git.

#### Built-in finding

```text
:find name         open a file by name, searching the 'path' option
:e dir/<Tab>       open a file with Tab completion on the path
gf                 open the file whose name is under the cursor
:b part            switch to a loaded buffer whose name contains "part"
:ls  Ctrl-^        list buffers; jump back to the alternate buffer
Ctrl-o  Ctrl-i     go back and forward through the jumplist
:vimgrep / :grep   search contents into the quickfix list
```

`:find` searches the directories in the `path` option. Adding `**` makes it search every folder below the current one, which is what the first lab cell does: `vim.opt.path:append('**')`, then `:find target.txt` opens `src/deep/target.txt` without you typing the folders, and `vim.fn.expand('%:h')` confirms it came from `src/deep`. `vim.fn.globpath('.', '**/*.txt', false, true)` returns the same set as a list, which is the building block for your own pickers. For contents, use `:vimgrep` or `:grep` into the quickfix list as in the Power Editing module. `:grep` calls an external program (the default is `grep`), and you can set `grepprg` to ripgrep, which is much faster and respects `.gitignore`: `vim.opt.grepprg = 'rg --vimgrep'` and `vim.opt.grepformat = '%f:%l:%c:%m'`.

#### Fuzzy finding

A **fuzzy finder** is a live list that narrows as you type, where the typed letters need to appear in the candidate in order but not next to each other: `mai` finds `src/main.lua` and `src/mail.py` but not `README.md`. Plugins such as **telescope.nvim**, **fzf-lua**, **snacks.picker** and **mini.pick** wrap this idea around many sources: files, buffers, grep results, git files, LSP symbols and references, help tags, commands, keymaps. They show a preview of the selected item and run an action on it. Neovim itself has a fuzzy matcher you can use: `vim.fn.matchfuzzy(list, 'mai')` returns the candidates ordered by match quality, as the lab shows: `['src/mail.py', 'src/main.lua']`.

The first task asks you to write the core of one: given a list of items and a query, keep the items that contain the query's characters in order (ignoring case), and sort by length, then alphabetically. It is a single pass over each candidate that advances a position in the query whenever it meets the next wanted letter; the candidate matches if the pointer reaches the end. Real scorers add bonuses for matches at word starts, consecutive letters and path separators, which is why a match like `main` on a file name beats the same letters scattered across a path. When a picker "feels wrong" it is usually the scoring or the sort order, and now you know where to look.

#### File explorers and bookmarks

A file explorer shows the tree. **netrw** is built in (`:Explore`, loaded in a normal session); **oil.nvim** is a popular alternative that shows a directory as an *editable buffer*, so renaming a file is editing a line and `:w` applies it; **neo-tree** and **nvim-tree** show a sidebar. For the few files you keep going back to, a bookmark plugin such as **harpoon** gives each a key. Neither replaces the jumplist and marks you learned earlier, which remain the fastest way to go back to where you just were.

## 2
### Compare, jump and merge

**Diff mode** compares two or more buffers side by side and highlights the differences. You can enter it from the command line (`nvim -d a.txt b.txt`) or from inside: run `:diffthis` in each window that should take part. The lab does it with two windows, the current file and `other.txt`:

```text
:diffthis       mark this window as part of the comparison
:diffoff        leave diff mode (:diffoff! for all windows)
:diffupdate     recompute after changes that were not noticed
]c   [c         jump to the next / previous change
do   dp         diff obtain: pull the change from the other buffer; diff put: push it there
:diffget  :diffput    the command forms, with a range or a buffer
```

Starting at the top of the first file (`a`, `b`, `c`), `]c` jumps to line 2, where it differs from `other.txt` (`a`, `B`, `c`, `d`), and `do` pulls `B` in, so the buffer reads `a`, `B`, `c`. Only the change under the cursor moves, which is what makes diff mode a precise merge tool and not a blunt copy. `dp` goes the other way. Diff mode folds the unchanged regions (`zo` opens one), and the `filler` flag in `diffopt` keeps the two sides aligned with blank lines.

The same comparison is available as data: `vim.diff(a, b, { result_type = 'indices' })` returns the changed hunks as `{ start_a, count_a, start_b, count_b }`, and the lab prints `[[2, 1, 2, 1]]` for "line 2 changed". Without that option it returns a unified diff as text. This is the function a plugin uses to apply formatter output as a minimal edit, the idea from the previous lesson.

#### Merge conflicts

During a Git merge, conflicted files contain `<<<<<<<`, `=======` and `>>>>>>>` markers. You can resolve them as plain text, but a **three-way diff** (the common ancestor, ours, theirs and the result) is clearer, and `git mergetool` can open Neovim in that layout, with `do`/`dp` and `:diffget` choosing a side. The **vim-fugitive** plugin wraps Git in commands such as `:Git`, `:Git blame` and `:Gdiffsplit`, and **diffview.nvim** shows changes across a whole commit or a merge in one tab.

## 3
### Hunks, signs and what plugins do

A **hunk** is a contiguous chunk of changed lines. Git integrations such as **gitsigns.nvim** show added, changed and removed lines in the sign column, let you jump between hunks, preview them, stage or reset a single hunk, and show `git blame` for the current line. Underneath, they all do what this step builds: run Git, parse the hunks, and draw marks.

#### Reading `git diff -U0`

`git diff` normally shows three lines of context around each change, which is useful to read and noise for a sign column. With `-U0` (zero lines of context) each hunk is just its header and its lines:

```text
@@ -2 +2 @@ one
-two
+TWO
@@ -4,0 +5 @@ four
+five
```

The header `@@ -a,b +c,d @@` says: in the old file, `b` lines starting at line `a`; in the new file, `d` lines starting at line `c`. When a count is missing it means 1, and a count of **0** means the hunk has no lines on that side. So `-2 +2` is "line 2 changed", and `-4,0 +5` is "no old lines at 4, one new line at 5": a pure addition. A pure deletion would be `+c,0`, which marks no line in the new file (a sign plugin marks the line before it). The lab's output above is exactly the diff of `one two three four` against `one TWO three four five`, with the `-U0` and `--no-color` flags that make it stable for parsing.

The second task parses it. The pattern is `^@@ %-%d+,?%d* %+(%d+),?(%d*) @@`: skip the old side, capture the new start `c` and the optional count `d`. The count is `1` when `d` is empty, and the changed lines are `c` to `c + count - 1`. The check starts from six lines, edits the second, deletes the fourth and adds two at the end, and expects `[2, 6, 7]`: line 2 changed, nothing for the deletion, lines 6 and 7 new. It also checks that an unchanged file returns nothing. Note that this runs the real `git` against a real repository the check creates, so the parsing is tested on actual output, not a sample.

#### Drawing signs with extmarks

An **extmark** is a position in a buffer that the editor keeps up to date as text changes, with optional decoration. `vim.api.nvim_buf_set_extmark(buf, ns, row, col, opts)` creates one, and `opts.sign_text = '+'` makes it show a sign in the sign column (up to two characters). Like diagnostics, extmarks belong to a **namespace**, so `nvim_buf_clear_namespace(buf, ns, 0, -1)` removes all of yours in one call. The harder task combines everything: compute the changed lines, clear the namespace, set one extmark per line (zero-based rows, so line 2 is row 1), and return how many marks exist. The check runs the function **twice** and requires the same count both times, which is the test that you cleared before drawing, and then reads the extmarks back from the buffer and checks their rows and text.

Real plugins do the same with more care: they compare the buffer to the index, not to the file on disk, so unsaved changes show up; they re-run on `TextChanged` with a debounce; they use `vim.system` asynchronously; and they draw different signs for added, changed and removed lines. The plugin's core is still about two dozen lines of what you have just written.

#### Debugging, briefly

One more IDE capability lives outside this module's labs. **Debugging** uses the **Debug Adapter Protocol** (DAP), a sibling of LSP: a debug adapter per language speaks a standard protocol to a client in the editor. **nvim-dap** is that client, with companion plugins for a UI, and it gives you breakpoints, stepping and variable inspection inside Neovim. The shape is the same as the language servers: a program you install, a configuration that says how to start it, and keys you bind.

#### Choosing

Start with the built-ins: `:find` with `path+=**`, `:vimgrep` or `:grep`, `:b`, the jumplist and diff mode will carry you a long way. Add a picker when the project grows past what you can hold in your head, a Git plugin when you stage hunks often, and an explorer if you like to see the tree. Keep each addition small, and learn what it does underneath; that is what lets you debug it when it breaks.
