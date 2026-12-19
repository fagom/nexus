## How the finding tools differ

`:find` and `gf` resolve a name against the `path` option, a list of directories with wildcard support (`**` for any depth, `;` for upward search). They are fast because they walk directories on demand and need no index, but on a huge tree a `**` walk is slow and returns everything. Pickers solve this by listing files with a fast external tool (`fd`, `rg --files`, or `git ls-files`), which respect ignore files, and by running the search incrementally, in the background, as you type. Their matching is a scoring function over strings; their user interface is a prompt, a results window and an optional preview, all built from ordinary buffers and floating windows. Understanding that a picker is just *a source of items*, *a scorer* and *an action* explains why they can search everything from files to commands.

The jumplist records positions you left with a "jump" command (a search, `G`, `%`, a mark jump, a `gd`). `Ctrl-o` and `Ctrl-i` move through it, and it is per window. Together with the changelist (`g;` and `g,`) and marks, it is the editor's own memory of where you have been, which pickers and bookmark plugins supplement but do not replace.

## Diff mode and Git underneath

Diff mode keeps, for each buffer, a set of changed and filler lines computed by a diff algorithm. Neovim uses its built-in implementation by default (`diffopt` contains `internal`) and exposes options such as `algorithm:histogram` and `indent-heuristic` that change which of several equally valid diffs you see. Differences you see in `git diff` and in `:diffthis` can therefore differ slightly, even though both are correct, which matters when you parse one and compare it with the other.

Git's own diff output is a stable, documented format, which is why every integration parses it. The risk is in the details: `--no-color` and a fixed `-U0` keep the format simple, `--` before a path stops a file named like an option from being misread, renames need `-M`, and binary files produce no hunks. For a sign column you usually diff the buffer's *current text* against the index, not the file on disk, by piping the buffer to `git diff --no-index` or by diffing against `git show :path` with `vim.diff`. Our lab uses the file on disk for clarity, so a change appears only after the file is written.

## Decisions and trade-offs

**Built-in tools, a picker, or both.** Built-ins are always available, work on any machine you SSH into, and never break after an update. A picker is far faster on a large project and unifies many searches under one interface. Most people use a picker daily and keep the built-ins for remote sessions.

**Explorer styles.** A sidebar tree suits browsing an unfamiliar project. A buffer-based explorer like oil.nvim suits file management with all your editing skills. Neither is needed if you navigate by name, which is usually faster once you know the project.

**Where Git lives.** Terminal Git is always available and always correct. In-editor integrations are faster for the small, frequent actions (stage this hunk, blame this line, compare with HEAD) and slower to learn for the rare, complicated ones (rebase, bisect), for which the terminal or a dedicated tool remains the right place.

**Signs for the file or the buffer.** Diffing the buffer shows unsaved changes and needs a temporary copy or an input pipe; diffing the file is simpler and refreshes on write. Pick by whether stale signs between saves would bother you.

**Debugging in the editor or elsewhere.** DAP in the editor keeps you in one place and uses your key bindings. A standalone debugger or an IDE for that language may offer richer tools. The decision is usually made by how much of your debugging is interactive: a quick breakpoint session is fine in the editor, a hard concurrency bug may want a specialised tool.

## How it fails

Navigation fails when **the path is wrong** (`:find` finds nothing because the file is outside `path`), when **a glob returns too much** (build directories and dependency folders), when **a picker's file listing disagrees with `.gitignore`** and shows what you do not want, or when **a bookmark points at a file that moved**. Diff mode fails when **windows fall out of sync** after an edit (`:diffupdate` fixes it), when **`do` is pressed on the wrong side**, and when **whitespace differences** hide real ones (or show too many; `diffopt+=iwhite` changes it). Git parsing fails on **hunk headers with missing counts** (the 1-default), **zero-count hunks** (a deletion marks no new line), **renamed or binary files**, **a file outside the repository**, **running Git from the wrong directory**, **colour codes** in the output (`--no-color`), **localised output**, and **huge diffs** that take long to parse. For signs: **duplicated marks** from not clearing the namespace, **off-by-one rows** from mixing one-based and zero-based lines, and **stale marks** after the buffer changes because the diff was not recomputed.

## In production

Daily use is mostly a handful of habits: jump back with `Ctrl-o`, use a picker for files and grep, look at hunks before committing (`:Gitsigns preview_hunk`-style commands, or `git diff` in a terminal), and use diff mode to compare a file with another version. On remote machines or in containers, where plugins may not exist, the built-in tools and plain `git` are what you have, so knowing them is a form of insurance. In a team, the shared practices are in Git (small commits, readable diffs, a formatter that keeps diffs free of noise) and not in the editor. For code review, comparing a branch against the base in a diff view, running the project's tests from quickfix and jumping through the changed hunks gives a fast, thorough read.

## Interview angles

A typical question is "how do you move around a large codebase?", where a good answer combines tools: a picker for files and text, LSP for symbols, references and definitions, the jumplist and marks for going back, and quickfix for lists of results. Another is "how do you review or merge changes in the editor?", for which you describe diff mode (`:diffthis`, `]c`, `do`, `dp`) and a three-way merge. For a deeper, systems-oriented prompt, you can explain how a sign column integration works: run `git diff -U0`, parse hunk headers into line ranges, place extmarks in a namespace, clear before redrawing, and recompute on change. Being able to describe the edge cases, such as a zero-count hunk for a deletion, shows that you have really parsed the format and not copied a pattern.
