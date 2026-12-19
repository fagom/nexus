## Three structures, three stores

It helps to know where each of these lives. **Marks** are stored per buffer (lower-case), and globally with a file name (upper-case and the numbered marks). The global ones are written to the shada file on exit, which is why they survive a restart. **The jump list** is stored per window, with a maximum of 100 entries, and is also saved in shada. **The change list** belongs to the buffer and is also persisted for files you have edited before. **The undo tree** is held in memory for the buffer and saved to an undo file if `undofile` is set. Because the first three come from the shada file, `:set shada=` (empty) switches them all off, and the default, `!,'100,<50,s10,h`, remembers marks for 100 recent files and 50 lines per register.

Marks adjust as text changes. If the marked text is deleted, the mark is removed; if a whole region is changed by a command that replaces lines, such as `:%!sort`, the marks inside may be lost or collapsed to the edges. This is the reason for the occasional "my mark disappeared" moment after a large reformat.

## The undo tree, in more detail

Each change creates a numbered state, and the tree's nodes are *states of the text*, not commands. `u` walks up to the parent; `Ctrl-r` walks down to the most recently created child on the current path. `g-` and `g+` move by sequence number, so they visit states in the order they were made, hopping across branches. `:undo N` jumps straight to state N, and `:earlier` and `:later` accept a time (`10s`, `5m`), a count of changes, or `f` for file writes. The `undotree()` function returns `seq_cur`, `seq_last`, a `save_cur` and `save_last` for the file-write states, and an `entries` list that describes the structure, which is how undo-tree plugins draw their view.

One subtle point is the **undo block**. A block is the set of changes undone together. Normal-mode commands are blocks of their own. In Insert mode, a block ends when you leave Insert mode, or when you press `Ctrl-g u`, or after moving the cursor with arrow keys, which creates a new block as a side effect. Plugins that make several edits from a single action should use `:undojoin` so that the user can undo them with one `u`. Poorly behaved plugins that do not do this show up as "I have to press undo five times to remove one thing".

## Decisions and trade-offs

**Marks or the lists.** Use the lists for transient navigation, because they cost nothing. Use lower-case marks for a place you want in the next few minutes. Use capital marks only for a handful of permanent anchors; if you set more than five or six you will forget what they mean. A fuzzy finder with a "recent files" or "buffers" source does much of the job of file marks without anything to remember.

**`undofile` or not.** Persistent undo is a safety net for accidents (closing a file, a crash, a bad merge into the buffer). The costs are disk space, a small startup delay for large histories, and, on a shared machine, a record of edits including sensitive text, kept in `stdpath('state')/undo`. A middle way is to enable it and exclude paths that should not be kept, using an autocommand on `BufWritePre` or a per-directory setting.

**Undo tree versus version control.** Undo stops at the *editor's* memory and the files it has seen. Git records only what you commit. They cover different gaps: undo restores text you changed five minutes ago and did not commit; Git restores a state from last week. Use `:earlier 1f` and `undofile` for the short term and small commits for the long term.

**How much to rely on `U`.** The capital `U` command undoes all recent changes on the last changed line, and itself counts as a change, so pressing `U` twice returns to where you started. It is useful for "I made a mess of this line", but because it behaves differently from `u`, many people avoid it.

## How it fails

**A mark pointing at the wrong place** after text moved around it. Marks move with insertions and deletions in the lines above them, but not with edits that replace the whole region. **A global mark opening a file that has moved or been deleted**, which gives an error and no jump. **`Ctrl-o` going somewhere unexpected**: the list records the *departure* point of each jump, so after several searches you travel back through all of them, one by one. A count helps. **`Ctrl-i` not working**: terminals send the same code for `Ctrl-i` and `Tab`, so a mapping of `Tab` can break it; keep `Tab` unmapped in Normal mode. **Losing a branch**: the tree is only kept while the buffer exists. If you wipe the buffer (`:bw`) or reload the file with `:e!` without `undofile`, the history is gone. And a related caveat: the undo history applies to the *buffer*, so changes made outside Neovim and reloaded are a new base state, and undo cannot go back across them. If you have unsaved work and see `W11: file changed`, think before you accept the reload.

**Too many undo levels in a long session.** `undolevels` of 1000 is a lot for text, but a macro run over a large file can create thousands of states. If you find undo unusably deep or the memory grows, set `undolevels` lower for such sessions.

## In production

In a long debugging session the jump list and change list save a lot of time: follow a call chain with `gd` (later), read, press `Ctrl-o` to come back, and use `g;` when you cannot remember what you changed. Before a risky bulk edit such as `:%s`, `:g` or a long macro, note the state number with `:undolist` or just trust `u` and `:earlier 1f`. When pairing, narrate which place you are returning to. Keep capital marks consistent with the project: `mA` on the main module and `mT` on the test file means you can alternate between them from anywhere. In a shared environment, check what is saved in shada and undo files before you give someone access to your home directory, since both can contain text from files you edited. On servers, `undofile` can make a read-only home directory a problem, so test your config where it will run.

## Interview angles

Questions here are usually about workflow: "how do you navigate a large codebase in Vim?" The answer to give is layered: search and `*` for names, the jump list to come back, marks for anchors, the change list to return to edits, and an LSP for definitions once you have it configured. "Have you ever lost work in Vim?" invites the undo tree story: you can describe `g-`, `:earlier` and persistent undo, and how a branch is made. A systems-minded interviewer may like to hear that the undo history is a tree of states, not a stack, and that the editor keeps it because the cost of storing the changes is small compared with the cost of losing them. If you are asked how you would explain this to a new team member, the best one-sentence answer is that Neovim records where you have looked, where you have changed and every version of the text, and gives you a key for each.
