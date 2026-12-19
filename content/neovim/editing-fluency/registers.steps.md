## 1
### Cut, copy and paste share a register

Imagine you want to swap two words on a line. You delete the first word with `dw`, move to the second, and paste with `p`. It works. Now imagine a slightly different job: you copy a name with `yiw`, move to a different word, delete it with `diw`, and press `p` to put your copied name in its place. You get the *deleted* word back instead of the name. If that has happened to you, you have met registers, and this lesson explains why it happened and how to make it never happen again.

A **register** is a named storage place for text. Neovim has dozens of them, and most of the time you use one without noticing: the **default register**, written `""` (two double quotes) and also called the unnamed register. Every command that removes or copies text puts the text into it:

```text
yiw    copy the word          -> text goes into the default register
dw     delete a word          -> the deleted text goes into the default register
ciw    change a word          -> the replaced text goes into the default register
x      delete a character     -> same
p      put (paste) whatever is in the default register after the cursor
P      put it before the cursor
```

There is no separate "clipboard for copying" and "clipboard for cutting". Delete is cut. Yank is copy. Both write to the same place, and whichever happened *last* wins. In the diagram, the first node is you and the second is that default register. The surprise at the start of this step is simply the rule in action: the `diw` came after the `yiw`, so it replaced the contents.

#### Characters and lines

A register remembers more than the text: it remembers its **type**. Text captured by a character motion such as `yiw` or `dw` is **charwise**. Text captured by a line operation such as `yy` or `dd`, or by a linewise motion such as `dj`, is **linewise**. A third type, **blockwise**, comes from a Visual-block selection.

The type decides how `p` behaves:

```text
charwise   p puts the characters right after the cursor, on the same line
linewise   p puts the text on a new line BELOW the current one (P puts it above)
blockwise  p puts a rectangle of text starting at the cursor
```

The lab shows both. On the two lines `one two` and `three`, `yiwjp` copies `one`, moves to the second line and pastes it right after the `t`, giving `tonehree`: the characters landed inside the line. `yyjp` instead copies the whole first line and puts it as a new line below the second one. Linewise text becomes a line of its own, which is why pasting a line "feels right" without you first finding an empty place for it.

`gp` and `gP` do the same as `p` and `P`, but leave the cursor *after* the pasted text, which is handy when you want to paste several times in a row. In code, `]p` pastes like `p` but adjusts the indentation of the pasted lines to match the current line, which saves reformatting.

#### Looking inside

The command `:registers` (or `:reg`) prints every register that has something in it, along with its type and the beginning of its contents. Try it after a few edits and you will see the default register, a handful of numbered ones, and the ones set by your last commands. For one register, `:reg a` prints just `a`. The lab calls `e.cmd("registers")` to show you the same thing, and `e.reg('"')` to read one register directly. When a paste does something odd, `:reg` is the first thing to try. It tells you exactly what `p` will put.

## 2
### Yank register, named registers, black hole

The default register is convenient and fragile. The rest of the registers exist so that you can keep something safe, throw something away, or read something that Neovim has stored for you.

#### The yank register: 0

Every **yank** stores its text in two registers: the default one, and register `0`. Register `0` is special because **deletes and changes never write to it**. It always holds the most recent *yank*. That fixes the problem from the first step:

```text
yiw      copy "name"             (default and 0 both hold "name")
wdiw     delete another word     (default now holds the deleted word, 0 still holds "name")
"0p      paste register 0        -> "name"
```

The syntax is simple: a double quote, then the register name, then the command. `"0p` means "paste from register 0". The harder lab pattern in the first task is exactly this: yank `new` once, replace one `old` with `viwp` (which puts the replaced word in the default register), and replace the other with `viw"0p`. If you do this often, it is worth remembering a rule of thumb: *when you are about to paste over something, paste from register 0*.

One more thing to know. In Visual mode, `p` replaces the selection with the register and puts the replaced text in the default register. A capital `P` in Visual mode replaces the selection **without** changing the default register in current Neovim. So `viwP` is another way to paste the same thing over several words in a row, and it needs no `"0`.

#### The numbered and small-delete registers

Deletes are not thrown away. A delete of a line or more shifts through `"1` to `"9`: the newest is in `"1`, the one before in `"2`, and so on, up to nine. That gives you a short clipboard history for free. If you delete three lines one at a time and then want the first back, `"3p` finds it. A delete of less than a line goes to the **small delete register** `"-` instead. A few motions (`%`, searches, `(`, `)`, `{`, `}`) always use `"1`, even for small deletes, because Vim's author considered them likely to be large.

#### Named registers: a to z

You choose these. `"ayiw` yanks the word into register `a`. `"ap` pastes from it. Nothing else touches them unless you ask, so they are the safe way to carry text across a lot of other editing. Use a named register when you are going to do other deletions between copying and pasting.

Uppercase letters **append**. `"ayy` copies a line into `a`; `"Ayy` adds another line *after* what is already there. The register then holds both. That is what the second lab task does: `"ayy` on line 1, `G` to the last line, `"Ayy`, and register `a` holds the two lines in order. It is a neat way to collect scattered lines or words and paste them together later.

#### The black hole: _

Sometimes you want to delete something and *not* disturb anything. The register `"_` is the **black hole**: whatever you send there disappears, and no other register changes. `"_dd` deletes a line and leaves your default register, register 0 and the rest exactly as they were. The harder task uses it: yank `keep`, delete the `junk` line with `"_dd`, and paste `keep` below `target`. Without the black hole, the deleted junk would have replaced `keep` in the default register.

#### Registers Neovim fills for you

A few registers are read-only, and they are surprisingly useful:

```text
".   the last text you typed in Insert mode
":   the last command line you ran
"/   the last search pattern
"%   the name of the current file
"#   the name of the alternate file
```

You can use them anywhere you can use a register: `":p` pastes the last command (handy when you want to edit it), and `".p` pastes the last thing you typed. In Insert mode and on the command line, `Ctrl-r` followed by a register name inserts its contents: `Ctrl-r 0` pastes the last yank, `Ctrl-r %` types the current file name. On the command line, `Ctrl-r Ctrl-w` inserts the word under the cursor, which is excellent in a substitute command.

There is also the **expression register**, `"=`, which evaluates an expression and uses the result. `Ctrl-r =` in Insert mode followed by `2*21` and Enter types `42`. You will rarely need it, but it is how you put the result of a calculation or a function into the text.

#### Writing registers directly

Registers are variables you can set. `:let @a = 'hello'` puts text in register `a`, and `:let @a = @a . ' world'` appends. In Lua, `vim.fn.setreg('a', 'hello')` and `vim.fn.getreg('a')` do the same, and the lab's `e.reg('a')` is the second of those. We use these functions when we write plugins later.

## 3
### The system clipboard and insert mode

All of the registers so far live inside Neovim. Text you yank is not in your operating system's clipboard, and text you copied in a browser is not in Neovim's default register. Two special registers connect them.

```text
"+   the system clipboard (what Ctrl-c and Ctrl-v use in other programs)
"*   the primary selection (on X11: the highlighted text, pasted with a middle click)
```

`"+y` yanks to the clipboard and `"+p` pastes from it. In Visual mode, `"+y` copies the selection. On macOS and Windows, `+` and `*` are the same clipboard.

#### It needs a provider

Neovim itself does not talk to the operating system's clipboard. It runs a **provider**: a small tool it knows how to call, such as `pbcopy` and `pbpaste` on macOS, `xclip`, `xsel` or `wl-copy` on Linux, or `clip.exe` under WSL. If none is installed, `"+y` quietly does nothing useful. `:checkhealth provider` tells you which one Neovim found, or what is missing. The lab's editor runs in a sandbox with none of these, which is why the lab never uses `"+`.

Over SSH, the clipboard of the remote machine is not the clipboard of the computer you are sitting at. Many terminals understand a special escape code called **OSC 52** that carries clipboard text from the remote program to the local terminal. Neovim 0.10 includes a small module for this (`vim.ui.clipboard.osc52`) which you can set as the clipboard provider in your config. We cover that when we reach Lua configuration.

#### A common setting, and its trade-off

Many people put this in their configuration:

```lua
vim.opt.clipboard = "unnamedplus"
```

It makes the *default* register use the system clipboard, so plain `y` and `p` work with other programs. That is convenient: copy in a browser, paste in Neovim, and the other way around. The cost is that **every delete now overwrites your system clipboard**. If you copy a URL, delete a stray word in Neovim and then try to paste the URL in a browser, you get the word. Combine the setting with the habits in this lesson (`"_d` for deletes you want thrown away, or a mapping that does it), or leave the setting off and use `"+y` when you really mean to copy out. Neither is wrong. What matters is knowing which you have chosen.

#### Insert mode and the command line

You can paste a register while typing, without leaving Insert mode: `Ctrl-r {name}`. `Ctrl-r a` inserts register `a`, `Ctrl-r 0` the last yank, `Ctrl-r +` the clipboard. One catch: with a plain `Ctrl-r`, the text is inserted *as if you typed it*, so auto-indent and other insert-mode features apply, and a long paste can get indented oddly. `Ctrl-r Ctrl-r {name}` inserts the text literally and is safer for code. On the command line, the same keys insert into the command you are building, which is how you reuse the word under the cursor or the last search in a `:s`.

You can also paste with an Ex command: `:put a` puts register `a` on a new line below, always linewise, and `:put! a` puts it above. `:put` is useful in scripts and macros because it does not depend on the cursor's column.

#### Registers are the storage for macros

The next lesson but two records macros with `q`. A recorded macro is stored as **text in a register**, which is why `"ap` can paste it into your buffer to be edited and `"ayy` can store it back. Understanding registers as plain storage makes macros and many plugin tricks feel straightforward.

#### Putting it together

A solid set of habits for this lesson is short:

1. Think of **delete as cut**, and `""` as holding whatever came last.
2. When you are going to paste over something, use `viwp` and then `"0p`, or use `viwP`.
3. When you want to carry text through other edits, use a named register: `"ayiw`, later `"ap`. Use `"A` to collect.
4. When you want to delete and not disturb anything, use `"_d`.
5. When something pastes wrongly, run `:reg` and look.
6. Decide, once, whether `clipboard=unnamedplus` is for you.

The lab walks each of those through a real headless editor: you see the default register and register 0 change as you yank and delete, you print `:registers`, you collect lines with an uppercase register, and the tasks check that the final text and the contents of your named register are exactly right.
