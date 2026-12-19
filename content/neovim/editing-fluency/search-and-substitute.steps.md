## 1
### Slash, n and star

To find text in Neovim you press `/`, type a pattern and press Enter. The cursor jumps to the next match, and the match is highlighted. That is all a search is, and it is a **motion**: it moves the cursor, which means you can put an operator in front of it. `d/foo<CR>` deletes from the cursor up to (not including) the next `foo`. `y/;<CR>` yanks up to the next semicolon. The diagram's second node is the pattern you type, and the third is the set of matches it finds.

```text
/foo<CR>   search forward for foo
?foo<CR>   search backward for foo
n          jump to the next match in the same direction
N          jump to the next match in the opposite direction
*          search forward for the WORD under the cursor, as a whole word
#          the same, backward
g*  g#     like * and #, but also match inside longer words
```

`*` is the one that changes how you work. You are reading code, you see a variable called `total`, you press `*`, and the cursor is on the next place `total` is used. Press `n` to keep going, `N` to go back. The search is for the whole word, so `total` does not match `totals`. If you want partial matches, use `g*`.

Neovim wraps around at the end of the file by default (the option is `wrapscan`), and prints a short message such as `search hit BOTTOM, continuing at TOP` so that you know it happened. If the pattern is not in the file at all, you get `E486: Pattern not found`, and in the lab that raises an error, which is a quick way to see whether your pattern is right.

#### Seeing the matches

Neovim has two display options turned on by default. `incsearch` shows the first match *while you are still typing the pattern*, scrolling the screen if it has to. `hlsearch` highlights all matches after you finish. The highlight stays until you search for something else, which some people find noisy. `:nohlsearch` (short `:noh`) turns it off until the next search. Many configurations map a key such as `<Esc>` or `<leader>h` to `:noh`.

In the lab the text is `count counter recount count`, and you run `/count`, then `n` and `N`, printing the cursor each time. Notice that the search matches `count` *inside* `counter` and `recount` as well. That is because `/count` is a plain pattern with no word boundaries. The fix for that is in the third step.

#### Case

By default a search is **case-sensitive**. Two options change it. `ignorecase` makes it insensitive. `smartcase` (which only has an effect together with `ignorecase`) makes it sensitive again *if the pattern contains a capital letter*. The pair is the setting most people want: type lowercase and match anything, type a capital and mean it. The lab prints the cursor with and without it. You can also decide per search by writing `\c` (ignore case) or `\C` (match case) anywhere in the pattern: `/foo\c`.

#### Offsets and history

You can add an **offset** after the closing slash to land somewhere other than the start of the match: `/foo/e` puts the cursor on the end of the match, and `/foo/+1` on the line after it. `/` and `?` keep a history, so pressing `/` then the up-arrow recalls earlier patterns. Press `q/` to open the **command-line window**, an ordinary buffer containing that history that you can edit with every Normal-mode command, then run a line with Enter.

#### Search and then change: gn

There is a pairing worth remembering. After a search, `gn` is a motion and a text object that means "the next match". So `cgn` changes the next match, and then `.` repeats it on the next one. For example, to change three occurrences of `foo` into `X` while reviewing each:

```text
/foo<CR>    search once
cgnX<Esc>   change the match to X
.           change the next match too
.
```

That is a slower but safer way to replace than `:s`, because you see each change and can skip one (press `n` instead of `.`). Run on `foo bar foo baz foo` as `/foo<CR>cgnX<Esc>..`, it turns all three into `X`.

## 2
### Range, pattern, replacement, flags

For changing many places at once there is the **substitute command**. Its shape is the thing to memorise:

```text
:[range]s/{pattern}/{replacement}/[flags]
```

Every part is optional except the pattern. `:s/old/new/` replaces the first `old` on the current line. Each piece is adjustable on its own, and this is the whole skill.

#### The range

The range says which lines. Without one, only the current line is used.

```text
:s/a/b/          the current line
:%s/a/b/         every line in the file  (% is shorthand for 1,$)
:2,5s/a/b/       lines 2 to 5
:.,$s/a/b/       from the current line to the last
:.,+3s/a/b/      the current line and the next three
:'<,'>s/a/b/     the lines of the last Visual selection
:/foo/,/bar/s/a/b/   from the next line matching foo to the next matching bar
```

If you press `:` while in Visual mode, Neovim types `:'<,'>` for you, and then you add `s/...`. That is the usual way to substitute in a selection. A dot means the current line, `$` the last line, `'a` a mark, and a number is a line number. Offsets like `+3` combine with any of them.

#### The flags

Flags go after the last slash and change how the command behaves:

```text
g   replace every match on a line (without it, only the first)
c   ask for confirmation for each match (y yes, n no, a all, q quit, l last)
i   ignore case          I  respect case
n   do not replace: only count the matches
e   do not show an error if there is no match
&   keep the flags from the last substitute
```

The most common mistake is to forget `g`. With `:%s/count/N/` and the text `count counter recount count`, only the first `count` on the line is replaced. In the lab, you run both forms and print the lines. Flags combine: `:%s/foo/bar/gci` asks about each match, ignoring case. The `n` flag is a quick way to count: `:%s/foo//gn` prints "7 matches on 5 lines" and changes nothing.

#### The replacement

In the replacement, a few characters are special:

```text
&        the whole text that matched
\1 \2    what was matched by the first, second ... group
\r       a line break (not \n, which would insert a NUL character)
\u \l    make the next character upper or lower case
\U \L    make everything upper or lower case, until \e or \E
~        the replacement used by the previous substitute
\=       evaluate an expression (an advanced feature)
```

Other delimiters are allowed, and they save you escaping slashes: `:%s#/usr/local#/opt#g` is much easier to read than `:%s/\/usr\/local/\/opt/g`. Whatever character follows `s` becomes the separator.

#### Repeating and previewing

`&` repeats the last substitute on the current line, `:&&` repeats it with the same flags, and `g&` repeats it on the whole file with the last pattern. If the pattern part is empty, Neovim reuses the last *search* pattern, so you can first search (and see that it highlights what you expect) and then write `:%s//new/g`. That habit prevents mistakes.

Neovim also **previews** the result as you type: the option `inccommand` is `nosplit` by default, which shows the replacement live in the buffer while you are still typing the command, and you can cancel with `Esc`. Use it. If the preview is wrong, change the command before pressing Enter. And remember that `u` undoes the whole `:s` in one step, however many lines it changed.

## 3
### Word boundaries and groups

A search pattern is a **regular expression**, but Vim's regular expressions have their own dialect with a few differences from the ones you may know. Understanding the dialect is what turns `:s` from "sometimes works" into a tool.

#### Magic

By default, in a "magic" pattern, only a few characters are special on their own: `.` (any character), `*` (zero or more), `[ ]` (a set), `^` and `$` (the start and end of a line). Others need a backslash to *become* special: `\+` (one or more), `\?` (optional), `\|` (or), `\(` and `\)` (a group), `\{n,m}` (a count). That is the reverse of what most languages do and it is the reason many people find Vim patterns hard to type.

The cure is the **very magic** switch, `\v`, at the start of a pattern. After `\v`, most punctuation is special without a backslash: `( ) + ? | { }` mean what they mean in Python or JavaScript. The lab's second task uses it:

```text
:%s/\v(\w+), (\w+)/\2 \1/
```

`\w+` is "one or more word characters", the parentheses capture, and `\2 \1` writes the two captured words back in reverse order. On `Rao, Asha` the result is `Asha Rao`. There is also `\V` ("very nomagic"), in which only the backslash is special and everything else matches itself. Use it to search for text like `a.b*c` literally without escaping anything.

#### Word boundaries

`\<` matches the start of a word and `\>` matches its end. They are how you avoid the problem from the first step. `/count` finds `counter` and `recount`, but `/\<count\>` matches only the standalone word. That is exactly what `*` does behind the scenes (it searches for `\<word\>`), and it is the first task in the lab:

```text
:%s/\<count\>/total/g
```

renames the variable on every line without touching `counter`, `recount` or `counting`. In very magic mode the same thing is `\v<count>`, because `<` and `>` need no backslash there.

#### Useful pieces

```text
\w  word character     \W  not a word character
\d  digit              \s  white space
\a  letter             \l  lower-case letter    \u  upper-case letter
.   any character      .*  anything       .\{-}  as little as possible (non-greedy)
\zs  \ze   set where the "real" match starts and ends
\(a\|b\)   a or b      (in very magic:  (a|b))
```

`\zs` and `\ze` are an under-used pair. `:%s/foo\zsbar/X/` matches `foobar` but replaces only `bar`, which lets you use context without capturing it. The harder lab task uses a group and `\u` in the replacement: `:s/_\(\a\)/\u\1/g` finds an underscore followed by a letter and replaces both with the capitalised letter, so `get_user_name` becomes `getUserName`.

#### Choosing between tools

You now have several ways to change text in many places, and the useful skill is to choose among them:

- A **count** or `.` for a few repeats of one change.
- **`cgn` and `.`** when you want to look at each match as you go, or to skip some.
- **`:s`** when the change is described by a pattern and applies to a set of lines you can name.
- **A macro** (a later lesson) when the change involves several different steps or depends on the shape of the line.
- **`:g`** (a later module) when you want to act on lines that match a pattern.

#### Habits that prevent damage

Substitute can change a lot in a moment, so a few habits matter. Search for the pattern first, and see that it highlights the right things. Reuse it with an empty pattern, `:%s//new/g`. Watch the preview. If a range is risky, use the `c` flag. And since the whole command is one undo step, `u` is always the way back; in the lab, the check compares the whole buffer, so a pattern that changed too much, such as `counting` or a line you did not mean, fails the task. Learn to read the result as carefully as you write the command.
