## The model behind ranges

An Ex command is parsed in a fixed order: optional range, command name, optional bang, then arguments. Ranges are resolved to line numbers *before* the command runs, using the current state of the buffer, and an out-of-range address produces `E16: Invalid range`. The cursor matters in two places: a missing range means the current line, and a pattern address such as `/foo/` searches from the current line (or from the end of the previous address when separated with a semicolon). Some commands change the default: `:g` and `:w` default to the whole file, while `:d`, `:s` and `:normal` default to the current line. When a command seems to act on the wrong lines, the range or its default is nearly always the reason, so `:echo line('.')` and an explicit range are the quickest fixes.

## What `:global` does internally

Neovim marks lines with an internal flag in a first pass, then visits flagged lines in ascending order and executes the command with the cursor on each. If the command deletes a line, its flag goes with it; if the command moves a line, the flag moves too, which is why `:g/x/m0` works on all lines. Because the marked set is fixed in the first pass, lines that your command creates are not visited, so `:g/foo/t.` (duplicate) does not loop forever. The whole operation is a single undo block, and it sets the `'` mark and the last search pattern, so `n` after `:g/foo/d` jumps to the next `foo`. If the pattern is empty, the previous search pattern is used, which lets you test a pattern with `/` before using it.

A `:g` inside another `:g` cannot be given a range (`E147`), but `:normal` can run Normal-mode keys inside it, and a `:g` can call `:s`, `:m`, `:t`, `:d`, `:y` and other commands, including a user command or a Lua command that you define, which is how plugins hook into the same feature.

## Decisions and trade-offs

**Ex command, macro or script.** Ex commands are concise and can be pasted into a chat, a commit message or a mapping. They are the best choice for line-oriented work. A macro is more natural for position-based edits. When logic is involved (branching, state, parsing), a short Lua function (`:lua`) or a script is clearer and less error-prone, and the next module teaches how to write one.

**`:g` versus `:v` versus a negative pattern.** Selecting the complement is often simpler with `:v` than with a negative look-ahead in a pattern. Use `:v/pattern/` for "every line without". The same idea gives the order-preserving trick in the harder task: to keep a subset in order, move the rest instead of moving the subset.

**External filters or built-in commands.** `:%!sort`, `:%!jq .`, `:%!python -m json.tool` and similar let you reuse any tool, but depend on what is installed on the machine and on how that tool treats errors: a failing filter can replace your text with an error message (use `u`). Built-in `:sort` is portable and has no external dependency. Prefer the built-in command when it does the job, and filters for anything else, for example formatters. A related point: `!` commands run in a shell, so the usual quoting and injection care applies if you ever build one from text.

**Range by number or by pattern.** Line numbers are brittle if the file changes; patterns (`:/BEGIN/,/END/`) describe the thing you mean and survive edits. Marks are in between: they follow the text but need you to set them.

## How it fails

The common failures are wrong ranges (a `:g` that you meant to restrict, a `:%` where you wanted the selection), **greedy patterns** (a `.*` that eats too much), **forgetting that `:g` is whole-file by default**, and a `|` that does not do what you expect because the command before it swallows the rest of the line. Another is **reversing instead of preserving order**, as with `:g/x/m0`. A different class of surprise: `:g` with a command that moves the cursor (such as `:normal G`) does not stop `:g` from visiting the remaining marked lines, but the cursor-relative addresses in a later command will be evaluated against the new position. A final trap is **`:g/pattern/normal` with mappings**: `:normal` respects mappings, so a custom mapping of one of the keys can change the result; use `:normal!` in anything you intend to reuse. If a `:g` command makes a mess, `u` undoes the entire thing, and `:earlier 1f` takes you back to the last save.

## In production

Ex commands are the everyday tools for cleaning data, preparing configuration and refactoring text. Typical real uses: delete debug lines (`:g/console.log/d`), collect all TODOs into a scratch buffer, strip trailing whitespace (`:%s/\s\+$//e`), sort import blocks (`:sort` on a visual range), format a pasted JSON blob through a filter, re-indent a block, turn a list of names into SQL with `:%normal`, or move a block between files with `:'<,'>w other.txt`. In a team setting, the commands themselves are easy to share, so a reviewer who asks "how did you change all of these?" gets a one-line answer. For repeated team tasks, consider adding them as user commands in a shared configuration or, better still, a formatter in CI so nobody needs to remember them. And as always on shared files, commit before a big `:g` so the diff shows exactly what changed.

## Interview angles

"How would you delete all lines matching X?" and "how would you reverse a file?" are classic Vim questions because they test whether you know `:g`. The strong answer gives the command, says how it works (mark, then execute), mentions that it is one undo step, and offers the safe workflow of previewing with `:g/pattern/` first. A follow-up may ask what you would do if the file were gigabytes: the honest answer is that an editor is not the right tool, and you would use `sed`, `awk`, `grep` or a script, perhaps through `nvim -es` for a Vim-specific pattern. That shows you know the limits of your tools, which interviewers value more than trivia.
