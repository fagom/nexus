## How playback works

When you press `@a`, Neovim takes the text of register `a` and **stuffs it into the input buffer**, as if you had typed it, ahead of anything you type next. That one fact explains almost everything about macros. Mappings apply, because typed keys go through the mapping layer. Options apply, because the commands run in the current buffer and window. If a key is waiting for more input (such as an operator), the following keys complete it. And if a command fails, Neovim **flushes the input buffer**, which discards the rest of the macro, and any further repetitions from a count. There is no loop construct and no conditional: a macro is straight-line code, and the only control flow is "stop on failure", plus recursion through `@a` inside itself.

That also tells you what a macro cannot do. It cannot branch on content (except by relying on a command to fail), it cannot hold state apart from registers and marks, and it records *keys*, not *meaning*: if you recorded `3w` and the lines differ in word count, you get different results. For anything that needs real logic, move to a Lua function or a short script, which the Lua module covers.

## Registers, again

A recorded macro is a charwise register in which special keys are stored as their raw bytes, such as `<Esc>` as 0x1b. That is why `:reg a` shows `^[`. You can store a macro under a register and call it with `@`, but you can also call a register that holds ordinary text: `:let @a = 'Ahello'` then `@a` appends `hello`. And you can run a register as an *Ex command* with `:@a`, which treats its text as command lines. These tools make it possible to build macros programmatically, keep a library of them in a file, and bind them to keys with mappings that call `@a`, though a mapping to a real function is usually cleaner.

Note that recording overwrites the register's earlier contents, and that `qA` (capital) appends. Also note that a macro that contains `y` or `d` changes register `0` and the default register as it runs, which can interfere with anything you had yanked. Use a named register or the black hole inside the macro (`"_dd`) if it matters.

## Decisions and trade-offs

**Macro versus `:normal` versus `:s`.** `:normal` is shorter when the edit is the same on each line and you can name the lines. A macro is better when the edit has different steps or depends on the line's content. `:s` is better when the change is a pattern. A rare but real consideration is *reviewability*: a substitute or `:normal` command can be pasted into a message or a commit description, while a macro is a string of keys few people can read.

**Recursive macro versus a large count.** A count such as `1000@a` is simple to type and easy to read, and stops at the first failure just as a recursive macro does. The self-calling form has the advantage that you do not guess the count. But it relies on a failure to end, and if nothing ever fails (a macro that ends with a search on a wrapping file), it runs forever, in which case `Ctrl-c` interrupts it. For safety, use a count when you can estimate one.

**Macro on one file, or many.** For a change across files, `:argdo normal @a | update` or `:cdo normal @a | update` (after filling the quickfix list) works well, but a mistake is repeated on every file. Commit first, run the macro on two files, read the diff, then run it on the rest.

**Keep or discard.** Most macros are one-offs: record, run, forget. If you notice you record the same macro twice, it deserves a name: a mapping, a command or a Lua function in your configuration.

## How it fails

The failures are quiet. A macro that **stops early** because a command fails on an unusual line leaves some lines changed and some not, and the only sign is the cursor position. Count the changed lines afterwards, or search for a pattern that would be present only in unchanged ones. A macro that **does the wrong thing on lines that differ** (more words, no trailing comma) may modify them incorrectly while *succeeding*, which is worse than failing. Keep macros robust by using `f`, `t`, text objects and searches instead of fixed counts, and test on the odd lines first. A macro that **depends on a plugin or a mapping** can behave differently on another machine. A **recursive macro on a wrapping search** never ends. A macro recorded **with a typo** replays the typo; rerecord rather than patch. Finally, a macro that **includes undo or redo commands** can behave unpredictably, since playback is one undo block: avoid `u` inside macros.

If a macro has gone wrong, `u` (one press undoes a whole playback) is the escape hatch, and `:earlier 1f` goes back to the last save.

## In production

Macros are the tool for the tedious, one-off transformations of real work: reformatting a block of data pasted from a spreadsheet, converting a list of names into test cases, turning log lines into code, or applying the same rename-and-move to a dozen similar functions. They are also how experienced users handle edits that do not justify writing a script. In a team they are personal: they leave no trace in the repository, so the output has to be correct on its own, so review the diff afterwards. For changes that will be repeated by other people or in CI, write a script instead, and keep the macro for the first prototype. A useful discipline for large changes is to make the change in a branch, commit before you run the macro across many files, and look at the diff with `git diff --stat` and a skim of the first few files, since a macro that is subtly wrong is wrong everywhere.

On remote servers, macros recorded in one session are saved in the shada file, so they come back next time, which is both useful and the reason a half-working macro can surprise you days later.

## Interview angles

The interview-friendly version of this topic is "how do you automate a repetitive edit?" Answer with the ladder: count, dot, substitute, `:normal`, macro, and a script when it stops being a one-off. Show you know the rules of a good macro (known start, structural motions, known end) and the way it stops (failure, so a large count is safe). If asked about risks, mention that a macro succeeds on lines it should not have touched, so you test on odd lines and review the diff. For senior roles, the conversation often turns to when to stop using editor tricks and write real tooling: a good answer is that you use the editor for exploration and one-offs and move to a script, a codemod or a formatter the moment the change has to be repeatable, reviewable or run by someone else.
