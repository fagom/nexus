## 1
### File, buffer, window

Most editors blur three different things together, and Neovim keeps them apart. If you understand the difference, a great deal of confusing behaviour makes sense. The four boxes in the diagram are the layers: the **file** on disk, the **buffer** in memory, the **window** on the screen and the **tab page** that holds windows.

#### The file

A file is bytes on disk. Neovim does not edit it directly. When you run `nvim notes.txt`, or type `:e notes.txt` inside the editor, it reads the file and copies its contents into memory. From then on, your keystrokes change the copy. The file on disk changes only when you write: `:w`.

#### The buffer

The copy in memory is a **buffer**. A buffer holds the text, the undo history, the cursor position, the marks you set, the filetype and a few options that belong to it (such as which characters count as words). It remembers whether it has unsaved changes. It also has a name, usually the path of the file it came from, and a number that never changes while the editor runs.

A buffer can exist without being on screen. That sounds odd if you are used to editors where closing a tab closes the file. In Neovim, you can load twenty files and look at one of them; the other nineteen sit in memory with their changes intact, ready to come back instantly. Neovim also has `hidden` turned on by default, which means you can switch away from a buffer that has unsaved changes without being asked to save first. The changes are kept, the buffer is marked with a `+` in the buffer list, and `:wa` writes every modified buffer when you are ready. If your habit from another editor is "close the file when I am done", the Neovim habit is "leave it loaded and switch away".

#### The window

A **window** is a rectangle on the screen that shows one buffer. Each window has its own cursor position and its own scroll position, even when two windows show the same buffer. That last fact is useful: open the same file twice in two windows, and you can look at the top of a long file while you edit the bottom.

Closing a window does *not* close the buffer. That is the single most important consequence of the three-layer model, and it is the one that surprises people. The lab shows it: after `:close`, the window is gone but `:ls` still lists the buffer.

#### The tab page

A **tab page** is a layout: a set of windows arranged on the screen. It is not a file, and not a buffer. Tab pages exist so you can keep several window layouts and flip between them, for example one layout for writing code with a test beside it, and another for a long diff. If you come from editors where each tab is a file, you will be tempted to use tab pages that way. Resist, at least at first. Buffers are the tool for "several files", and windows for "see several at once". The next steps use both.

## 2
### Open, list, switch, close

#### Opening files

```text
$ nvim a.txt b.txt c.txt      start with three files loaded
:e path/to/file               edit a file in this window
:e!                           reload the file, discarding unsaved changes
:e .                          browse the current directory (the built-in file explorer, netrw)
:enew                         a new, empty, unnamed buffer
```

If a path does not exist, `:e new.txt` gives you an empty buffer with that name, and `:w` creates the file. If you start Neovim with several names, the first is shown and the rest are loaded in the **argument list**; `:next` and `:prev` step through them. That list is a separate idea from the buffer list, and you will meet it again when running a command over many files.

Tab completion works on the command line: type `:e src/ma` and press `Tab` to complete a path, and `Ctrl-d` shows all matches.

#### Listing buffers

```text
:ls
  1 #h + "a.txt"                  line 2
  2 %a   "b.txt"                  line 1
```

Each row is a buffer. The number is its identity. The flags tell its state:

```text
%   the buffer in the current window
#   the alternate buffer (the one you were in before this)
a   active: loaded and shown in a window
h   hidden: loaded, but not shown
+   it has unsaved changes
```

In the example, buffer 1 (`a.txt`) is hidden with unsaved changes, and buffer 2 is the one you are looking at.

#### Switching

```text
:b 2          go to buffer number 2
:b b.tx       go to the buffer whose name matches (if only one does)
:bn   :bp     next and previous buffer
Ctrl-^        switch to the alternate buffer (also :b#)
:bf   :bl     first and last
```

`Ctrl-^` (hold Ctrl and press the `6` key, which carries the `^`) is the one to adopt first. It flips between the two files you are working on, much like the "back" key on a remote. For most work, "this file and the one I was just in" is all the navigation you need. After that, `:b` with part of a name is quick, and a fuzzy finder plugin (a later module) makes it quicker still.

#### Saving and leaving

```text
:w            write this buffer
:w other.txt  write to another name, leaving this buffer named as before
:saveas new   write to a new name AND rename the buffer
:wa           write all modified buffers
:wq   :x      write and quit
:qa   :qa!    quit everything; with ! discard unsaved changes
:bd           delete the buffer from the list (unload it)
:bd!          the same, discarding unsaved changes
:bw           wipe the buffer completely
```

`:bd` is the "close the file" command. It refuses if the buffer has unsaved changes, unless you add `!`. Any other windows that were showing the buffer are closed, and the current window switches to another buffer. In the lab you will use `:bdelete` so that a file no longer appears in the list of open files, and in the harder task you will clear out several at once.

#### The working directory and file names

Neovim has a current working directory, shown by `:pwd` and changed with `:cd path`. Relative paths such as `:e src/main.py` start from there. Inside commands and mappings you can ask for parts of the current file's name with modifiers:

```text
%        the current file's path, as given
%:p      the full absolute path
%:h      the directory (head)
%:t      the file name (tail)
%:r      the name without its extension
%:e      just the extension
```

You use them as in `:echo expand('%:p')` or `:!python %`. The lab uses `fnamemodify(name, ":t")` to turn a long path into a base name, which is the same modifier. Also handy: `gf` opens the file whose name is under the cursor, which is how you follow an `import` or a path in a log.

#### When a file changes under you

If another program edits a file that you have loaded, Neovim notices when you return to the terminal and asks, or reloads it if there are no unsaved changes and `autoread` is set. `:checktime` forces the check. If you see a warning that the file changed since reading, you can choose to reload and lose your edits, or keep yours and overwrite with `:w!`. Reading the prompt before you choose saves real work.

## 3
### Windows and tab pages

A **split** divides the current window in two, and both show the same buffer until you switch one.

```text
:sp [file]      split horizontally (new window above)
:vsp [file]     split vertically (new window to the left)
:new  :vnew     split and open an empty buffer
Ctrl-w s        same as :sp
Ctrl-w v        same as :vsp
```

Notice where the new window goes. By default Neovim puts a horizontal split **above** and a vertical split to the **left** of the current window, and moves the cursor into it. Two options flip this: `splitbelow` and `splitright`. Many people turn both on so that new windows open where they read naturally (below and to the right). In your own configuration, later in this track, you will probably do the same. For the first lab task it matters, because the defaults put `:vsplit right.txt` on the left. The answer opens the right-hand file first and then splits to the left with `leftabove vsplit`, which says where the new window goes regardless of the options. Writing the position explicitly is a good habit for scripts.

#### Moving between windows

Every window command starts with `Ctrl-w`, called the window prefix. Then:

```text
Ctrl-w h j k l    move to the window left, below, above, right
Ctrl-w w          cycle to the next window
Ctrl-w p          go to the previous window
Ctrl-w c          close this window       (or :close, or :q)
Ctrl-w o          make this the only window  (or :only)
```

Moving windows and resizing them:

```text
Ctrl-w H J K L    move this window to the far left, bottom, top, right
Ctrl-w r  x       rotate or exchange windows
Ctrl-w =          make all windows the same size
Ctrl-w _  |       maximise height, width
Ctrl-w + -  < >   change size by one line or column (add a count: 10 Ctrl-w +)
```

You will not need all of these. A very common working set is: `:vsp` to open a second view, `Ctrl-w l` and `Ctrl-w h` to move, `Ctrl-w c` to close, `Ctrl-w o` to get back to one window when the screen is crowded, and `Ctrl-w =` to tidy the sizes.

#### Same buffer in two windows

Open the same file twice and edit it in one window: the other window changes at once, because they share the buffer. They do not share the cursor or the scroll, so you can keep a function signature in view while you edit its caller. This replaces the habit, in other editors, of scrolling back and forth.

#### Tab pages

```text
:tabnew [file]   a new tab page
:tabclose        close the current tab page
:tabonly         close every other tab page
gt   gT          next and previous tab page
2gt              go to tab page 2
:tabs            list them with their windows
```

Closing a tab page closes its windows, but not the buffers they showed. Use tab pages when you want to preserve a whole layout: for example, a tab with a diff in two windows, and a tab with your editing layout. If you find yourself opening one tab page per file, switch to buffers and splits.

#### The terminal

Neovim also has a built-in terminal. `:terminal` opens a shell in a window, which is a buffer of a special kind. Inside it you type as in a normal shell, and `Ctrl-\ Ctrl-n` returns you to Normal mode, where you can scroll and copy its output like any text. It is a good way to run tests next to your code in a split.

#### Putting it together

A realistic session looks like this. Start in the project folder with `nvim src/app.py`. Open the test file in a split with `:vsp tests/test_app.py` and move between the two with `Ctrl-w h` and `Ctrl-w l`. Use `Ctrl-^` to flip between the last two files in one window. When something is finished, `:w` it, and leave the buffer loaded. When the screen is crowded, `Ctrl-w o`. When you are done for the day, `:wa` and `:qa`. Nothing in that workflow needs the mouse or a file tree.

The lab makes each of these concrete with a real headless Neovim. You open files and watch `:ls` change, split windows and count them, read back the layout through Neovim's own API, and write functions that arrange windows and clean up buffers. The checks do not look at your code, only at what the editor looks like afterwards: two windows, side by side, with the right files, and one window left after the harder task.
