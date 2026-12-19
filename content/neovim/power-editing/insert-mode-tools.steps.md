## 1
### What Insert mode already gives you

You have been told twice now that Insert mode should be short, and the earlier lessons gave a reason: undo, repeat and speed all work better when you spend your time in Normal mode. But Insert mode itself is not as bare as it looks. It has a whole set of editing keys, and they let you fix, indent and insert things *without leaving*, so that a typing burst can stay one clean burst.

#### Deleting as you type

```text
Ctrl-h    delete the character before the cursor (same as Backspace)
Ctrl-w    delete the word before the cursor
Ctrl-u    delete everything on the line before the cursor
```

These are the same keys that many shells and terminals use, so your fingers may already know them. Say you type `hello wrold` and notice the typo. You can press `Ctrl-w`, which removes `wrold`, and type `world`. That is the second lab task: `A<C-w>world<Esc>`. It is faster than `Esc`, moving back, changing the word, and returning, and the whole fix is part of the same insert.

`Ctrl-u` is useful when you want to start the line again. In the lab, typing `one two three`, then `Ctrl-u`, then `x`, leaves just `x`.

#### Indenting

```text
Ctrl-t    indent the current line by one 'shiftwidth'
Ctrl-d    unindent it
```

You can indent or unindent the line you are typing on, wherever the cursor is in it, without moving. The line's indentation changes and the cursor stays where it was relative to the text. With `autoindent` on (the Neovim default), a new line starts with the same indentation as the previous one, so these keys are for the adjustments.

#### Pasting while typing

`Ctrl-r` followed by a register name inserts the register's text: `Ctrl-r a`, `Ctrl-r 0`, `Ctrl-r +`. The text is inserted as if you typed it, so autoindent and `textwidth` apply, which can mangle code. `Ctrl-r Ctrl-r a` inserts it literally, and `Ctrl-r Ctrl-o a` literally and without autoindent. There is also the **expression register**: `Ctrl-r =` opens a prompt on the command line; type `6*7` and press Enter, and `42` is inserted. That is a handy built-in calculator, and it can call any Vimscript or Lua function.

#### Copying from neighbouring lines

Two lesser-known keys:

```text
Ctrl-y    insert the character that is directly ABOVE the cursor
Ctrl-e    insert the character that is directly BELOW the cursor
```

Each press copies one character, and holding it down copies a run. It is a quick way to repeat part of a line you can see without leaving Insert mode.

#### Special characters

`Ctrl-v` followed by a key inserts that key *literally*: `Ctrl-v Tab` inserts a real tab even if you have `expandtab` on, and `Ctrl-v Esc` inserts the escape character. Followed by `u` and four hex digits, or three decimal digits, it inserts a Unicode character: `Ctrl-v u00e9` is é, and `Ctrl-v 065` is `A`. For accented letters and symbols, **digraphs** are easier to remember: `Ctrl-k` followed by two characters that suggest the result. `Ctrl-k e :` gives ë, `Ctrl-k a '` gives á, `Ctrl-k - >` gives →, `Ctrl-k E u` gives €. The command `:digraphs` lists all of them.

#### Starting an insert where you left off, and replacing

`gi` jumps to the place where you last left Insert mode and starts again. `gI` starts at column one (not the first non-blank like `I`). **Replace mode**, started with `R`, types over existing characters: on `abc`, `Rxy<Esc>` gives `xyc`. Backspace in Replace mode restores the original characters. `gR` is the "virtual" version, which respects tabs.

#### Undo breaks

A whole Insert session is one undo step. If you type for a long time and want finer steps, press `Ctrl-g u` at the point where you want a boundary, and a later `u` will stop there. Neovim also starts a new undo step when you move the cursor with the arrow keys in Insert mode, which is another reason to prefer `Esc` and Normal-mode motions.

## 2
### Ctrl-n, Ctrl-p and Ctrl-x

**Completion** saves typing and prevents typos. Neovim has a lot of it built in, and you do not need a plugin or a language server to use it.

#### Keyword completion

Type the first few letters of a word you have used recently and press `Ctrl-n` (next) or `Ctrl-p` (previous). Neovim searches for words that begin with what you typed and fills in the first match. In the lab, the buffer has `internationalization` and `interface`, and on a third line you type `inter` and press `Ctrl-p`: the nearest earlier match, `interface`, is inserted. Press `Ctrl-n` instead and you get the next match going forwards, which wraps round the end of the file and finds `internationalization` first. A further press moves to the next candidate.

Which words does it search? The option `complete` lists the sources, and the default `.,w,b,u,t` means: the current buffer, buffers in other windows, other loaded buffers, unloaded buffers, and tags. So completion works across everything you have open, which makes it surprisingly good for long identifiers: type three letters and `Ctrl-n`, and you have `customerAccountManager` without typing it. It matches **text**, not meaning, so it knows nothing of types or scopes, but that is also why it works in any language, in a log file and in a commit message.

When more than one match exists, Neovim shows a **menu**. While the menu is open, `Ctrl-n` and `Ctrl-p` move through it, `Ctrl-y` accepts the highlighted choice, and `Ctrl-e` cancels and returns to what you typed. Any other character you type closes the menu and goes on typing. The `completeopt` option controls how the menu behaves, for example whether the first match is pre-selected. Plugins in the later IDE module set it to `menu,menuone,noselect`.

#### Specialised completion with Ctrl-x

`Ctrl-x` starts a **sub-mode** where the next key chooses a source:

```text
Ctrl-x Ctrl-l    whole lines, from the open buffers
Ctrl-x Ctrl-f    file names, relative to the working directory
Ctrl-x Ctrl-k    words from a dictionary file (the 'dictionary' option)
Ctrl-x Ctrl-]    tags
Ctrl-x Ctrl-o    "omni" completion: language-aware, provided by the filetype
Ctrl-x Ctrl-v    Vim commands and options (useful when editing config)
Ctrl-x s         spelling suggestions
```

After `Ctrl-x` you keep pressing the second key (or `Ctrl-n` and `Ctrl-p`) to cycle. Line completion is great for repeated lines of code; file name completion is how you type a path in a script without leaving the editor. Omni completion works with whatever function the current file type provides. When a language server attaches to a buffer, Neovim sets `omnifunc` to use it, so `Ctrl-x Ctrl-o` becomes language-aware completion even without any plugin. The IDE module returns to this when it sets up servers.

#### Where completion can mislead

Completion fills in the *first* candidate immediately if `noselect` is not in `completeopt`, as in the lab, so after a quick `Ctrl-n` the text is already inserted and you can press `Esc`. If you type the next character when the menu is open, it continues as normal, so the inserted guess is replaced. If you are unsure, look at the menu before you leave. And remember that the buffer words come from everything you have loaded, so a leftover buffer from earlier in the day can supply a suggestion you do not expect.

## 3
### Ctrl-o, digraphs, abbreviations

#### One Normal-mode command

Sometimes in the middle of typing you need something that is easy in Normal mode: jump to the start of the line, delete the rest of the line, scroll the window, search. Pressing `Esc` and coming back with `i` or `a` costs two keys and loses your place a little. **`Ctrl-o`** is the shortcut: it runs *one* Normal-mode command and then returns you to Insert mode.

```text
Ctrl-o 0       jump to the start of the line and keep typing
Ctrl-o $       jump to the end
Ctrl-o D       delete to the end of the line
Ctrl-o zz      centre the screen on this line
Ctrl-o dd      delete the whole line
```

The harder lab task uses it: `ihello world<C-o>0# <Esc>` types `hello world`, jumps to the start of the line without leaving Insert mode, and types `# `, giving `# hello world`. The check even insists that there is only one `Esc` in your keys, and it is the last one.

Know what `Ctrl-o` does to history: it **ends the current insert and starts a new one**. So `u` undoes only the text typed after the `Ctrl-o`, and `.` repeats only that part. For example, typing `one`, `Ctrl-o 0`, `two` and `Esc`, then pressing `u` once, removes `two` but leaves `one`. If you want the whole thing to repeat as one, avoid `Ctrl-o` in the middle of it.

#### Abbreviations

An **abbreviation** replaces a short word with a longer text as you type. You define one with `:iabbrev`:

```text
:iabbrev teh the
:iabbrev tw Twitter
:iabbrev addr 12 Park Lane, Springfield
```

When you type the abbreviation and then a **non-word character** (a space, punctuation, or `Enter`), Neovim replaces it. Typing `teh ` gives `the `. That is a good typo fixer, and a quick way to enter text you type often. It is only expanded when it stands as a whole word: `bateh` does not expand. To type the abbreviation without expansion, press `Ctrl-v` before the space. To remove one, `:iunabbrev teh`; to see them, `:iabbrev` with no arguments. Abbreviations last until you quit unless they are in your configuration file, which is where the Lua module will put them.

There are two other commands in the family: `:cabbrev` for the command line (a common one fixes `W` to `w`), and `:abbrev` for both. And `:inoreabbrev` is the version that does not use mappings in the replacement, which is the safe default when you script them.

An abbreviation is simpler than a *snippet* (a template with places to jump between), which the IDE module covers. If what you want is "when I type `ifmain`, insert a whole block with blanks to fill in", use a snippet plugin. If what you want is "when I type `teh`, write `the`", use an abbreviation.

#### Putting it together

A good way to learn these is to attach each to a problem you have. Typos at the end of a line: `Ctrl-w`. A long identifier: `Ctrl-n`. A path: `Ctrl-x Ctrl-f`. A jump while typing: `Ctrl-o`. An accent: `Ctrl-k`. A phrase you type daily: an abbreviation. Each saves a handful of keystrokes, and together they make short Insert sessions even shorter.

The lab puts each of these through a real headless editor. You complete `inter` with both `Ctrl-n` and `Ctrl-p`, delete as you type, run one Normal-mode command from Insert mode, insert a digraph, and define an abbreviation and watch it expand. The tasks then ask for completion, for a word fix with `Ctrl-w`, and for the single-session `Ctrl-o` edit.
