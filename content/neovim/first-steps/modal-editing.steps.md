## 1
### The same key, different meanings

Open a terminal and start the editor on a new file:

```text
$ nvim notes.txt
```

You see an empty screen with a column of `~` marks down the left side, and a line at the bottom that names the file. Now type the word `hello`. If you expect letters to appear, you are about to be surprised: nothing is typed. Instead the cursor jumps around, and a new empty line may appear below. That is not a bug. It is the first and most important idea in Neovim.

When the editor starts you are in **Normal mode**, and in Normal mode every key is a *command*, not a letter. Your five keystrokes did this:

```text
h   move the cursor one character to the left
e   move to the end of the word
l   move one character to the right
l   move one character to the right
o   open a new line below the cursor and start typing text
```

The last one, `o`, is the interesting one. It did two things: it made a new line, and it switched you into **Insert mode**, where keys finally do mean letters. (The bottom of the screen now reads `-- INSERT --`.) You are the first node in the diagram, `you`, sitting in front of a keyboard that can say two quite different things depending on which mode the editor is in.

#### Why build an editor this way

Consider what a keyboard offers. There are roughly fifty keys that make characters. A modern editor has hundreds of commands: move by word, delete a line, indent, search, replace, jump to a definition, and so on. Editors that type whatever you press must find a way to reach the rest of the commands, and the usual answer is **modifier chords**: hold Ctrl, hold Alt, press a key. That works, but chords are slow to reach, tiring when repeated, and limited to the combinations your hands can make.

Neovim, like Vim and the older `vi` before it, takes another route. It splits the keyboard's meaning over *time* instead of over *finger positions*. In one mode the letters are text. In another mode the same letters are commands. Because commands are plain letters, there are far more of them within easy reach, and they can be strung together into short sequences. This is what people mean by "modal editing".

The design rests on an observation about how programmers work. Think about your own last hour in an editor. How much of it was typing new text, and how much was moving around, reading, selecting, deleting, copying, fixing something small and moving on? For most of us, reading and changing existing text dominates. So Neovim makes the **reading and changing** state the default (Normal mode), and treats **typing new text** as an excursion you take on purpose and end with `Esc`.

#### What a mode is, precisely

A mode is a state of the editor that decides how it interprets the next key. Nothing mysterious: it is the same idea as the Caps Lock key, only much more thorough. When Caps Lock is on, the `a` key produces `A`. When Neovim is in Normal mode, the `x` key deletes the character under the cursor, and when it is in Insert mode, the `x` key inserts an `x`. You do not have to guess which mode you are in, because Neovim tells you. By default the last line of the screen shows `-- INSERT --` in Insert mode, `-- VISUAL --` in Visual mode, and nothing at all in Normal mode. The absence of a label is itself the signal: *blank means Normal*.

You can also ask the editor. Type `:echo mode()` and press Enter: it prints a short code such as `n` for Normal, `i` for Insert, `v` for Visual and `c` for Command-line. The lab uses the same function, so the cells you run print the same letters.

#### The first loop

Every editing session is a repetition of one small loop, and it helps to say it out loud until it is automatic:

```text
Normal mode:   move to the place you care about
               press a key to start typing  (i, a, o ...)
Insert mode:   type the text
               press Esc
Normal mode:   move on
```

The keys that start Insert mode differ only in *where* typing begins:

```text
i    insert before the cursor
a    append after the cursor
I    insert at the start of the line (first non-blank character)
A    append at the end of the line
o    open a new line below and type there
O    open a new line above and type there
```

Learn just these six, and you can add text anywhere. You will use `A` and `o` most. Notice that `A` is much faster than reaching for the End key and then typing: one key, and your cursor is already at the end of the line in Insert mode.

#### Leaving Insert mode

`Esc` returns you to Normal mode, and it is a key you will press tens of thousands of times. Many people find it far away on the keyboard and remap another key to it (the Caps Lock key is a popular choice, done in the operating system, not in Neovim). Two other keys do a similar job. `Ctrl-[` is a different spelling of `Esc`: terminals send the same code for both, so it works anywhere and keeps your hands on the main keys. `Ctrl-c` also leaves Insert mode, but it is not the same: it skips abbreviation expansion and does not trigger the `InsertLeave` event that plugins listen to, so it can leave tools in a stale state. Use `Esc` or `Ctrl-[` as your habit.

## 2
### Normal, Insert, Visual, Command-line

There are more modes than two, and each exists for a reason. Four of them matter every day.

#### Normal mode

This is home base. Here you move (`h j k l`, `w`, `gg`, `G`), you change text with operators (`d` for delete, `c` for change, `y` for yank, which is Vim's word for copy), you undo with `u`, and you redo with `Ctrl-r`. The next two lessons cover motions and operators in detail. For now, hold on to one rule: **if you are not typing new text, you should be in Normal mode.** Beginners often stay in Insert mode and use the arrow keys, which works, but it throws away the thing that makes the editor fast.

Undo is worth knowing straight away, because it removes the fear of experimenting. Press `u` to undo the last change and `Ctrl-r` to redo it. In Neovim a whole stretch of typing in Insert mode, from the moment you pressed `i` until you pressed `Esc`, counts as **one** change. That means a single `u` removes a whole sentence you typed, and it is another reason to keep Insert sessions short: small sessions make small, useful undo steps.

#### Insert mode

This is the mode where keys are letters. It behaves much like any other editor, plus a few keys worth learning early:

```text
Ctrl-w   delete the word before the cursor
Ctrl-u   delete everything typed on this line before the cursor
Ctrl-h   same as Backspace
Ctrl-o   run ONE Normal-mode command, then come back to Insert
```

`Ctrl-o` is a small gem: if you are typing and realise you need to jump to the end of the file, `Ctrl-o` then `G` does it and returns you to typing, without ever pressing `Esc`.

#### Visual mode

Visual mode **selects** text so that a command can act on it. There are three kinds, all entered from Normal mode:

```text
v        select by character
V        select whole lines
Ctrl-v   select a rectangular block of columns
```

After entering Visual mode you move the cursor (with any motion) to stretch the selection, and then press an operator: `d` deletes it, `y` copies it, `>` indents it. The highlighted region follows the cursor, and the label at the bottom shows `-- VISUAL --`, `-- VISUAL LINE --` or `-- VISUAL BLOCK --`. Visual block is the one with no real equivalent in a plain editor: select a column of text across several lines, then `I` to insert text before the column on every line at once. The harder lab task uses exactly that to comment out three lines in seven keystrokes.

If you prefer to think "select, then act", Visual mode is how you do it. If you prefer to think "act on the thing I name", you will use operators with motions, which the third lesson builds on. Both are fine. Experienced users mix them freely.

#### Command-line mode

Press `:` in Normal mode and the cursor jumps to the bottom line, which now shows a colon. This is **Command-line mode**, where you type an **Ex command** and press Enter to run it. Ex commands come from the old `ex` line editor that sits underneath Vim, and they are the way you reach anything that is not a single keystroke: saving, quitting, searching and replacing across a file, opening files, changing settings.

```text
:w            write (save) the file
:q            quit this window
:wq           write and quit
:q!           quit and throw away unsaved changes
:e other.txt  edit another file
:set number   turn on line numbers
:help         open the built-in manual
```

Two more Command-line cousins use `/` and `?` instead of a colon: they start a search forwards or backwards. You will meet them in the search lesson.

#### The other modes

For completeness, three more exist. **Replace mode** (`R`) types over existing text instead of pushing it along. **Operator-pending mode** is the brief state after you type an operator such as `d` and before you type the motion; if you press `d` and then wait, the editor is in this mode, waiting for you to finish the sentence (the lab prints `no` for it, which is the code `mode()` gives). And **Terminal mode** belongs to Neovim's built-in terminal: inside a `:terminal` buffer, keys go to the shell until you press `Ctrl-\ Ctrl-n` to come back to Normal mode.

#### Getting out, and looking things up

The command that scares newcomers is quitting, so here is the full set in one place:

```text
:q        quit (refuses if there are unsaved changes)
:q!       quit and discard changes
:w        save
:wq       save and quit
:x        save only if changed, then quit
ZZ        the same as :x, in Normal mode
ZQ        the same as :q!, in Normal mode
:qa       quit every window
:wa       write every modified buffer
```

When any of them fails, Neovim tells you why in the bottom line, usually with an error code such as `E37: No write since last change`. The numbers are searchable in the help: `:help E37`.

Neovim ships a very good manual, and the habit of asking it will serve you for years. `:help` alone opens the front page. `:help w` explains the `w` motion. The help uses small prefixes to say which mode a key belongs to: `:help i_CTRL-W` is the Insert-mode `Ctrl-w`, `:help v_o` is `o` in Visual mode, `:help c_CTRL-R` is `Ctrl-r` on the command line, and a name in single quotes such as `:help 'shiftwidth'` is an option. Inside a help page, `Ctrl-]` follows the link under the cursor and `Ctrl-t` goes back. If you do not know the name of a topic, `:helpgrep word` searches the whole manual. There is also a built-in interactive tutorial: run `:Tutor` inside Neovim, or `vimtutor` in a shell. It takes about half an hour and is a fine way to build muscle memory for what this lesson names.

## 3
### Keys are a language

The title of this step is the reason the whole editor exists. A command such as `x` is a letter. But Neovim commands combine, and the combinations form a small language with a grammar: counts, verbs and nouns. Later lessons spell it out. Here is a taste, so you can see where the first two lessons are heading.

```text
x        delete the character under the cursor
dw       delete a word            (d = delete, w = word motion)
d2w      delete two words
3dd      delete three lines       (dd = this line, 3 = three times)
ciw      change the word under the cursor
ci"      change the text inside double quotes
```

None of these is a separate "feature" with its own name to memorise. They are sentences built from a handful of verbs and nouns. That is why people who have used Vim for years speak of editing "in sentences", and why they can edit with their eyes on the text rather than on the menu: they know what they want, say it, and it happens.

#### The cost, honestly

It would be wrong to promise this is painless. For the first week or two you will be slower than in your old editor. You will press `Esc` constantly, you will type in Normal mode by accident, and `dw` will take you longer than Backspace and Delete. That is normal and temporary. What you are buying is a vocabulary that scales: an experienced user's edit costs the same number of keys whether the file has ten lines or ten thousand, because the verbs and nouns do not change.

The most reliable way through the slow period is deliberate practice in small pieces. Do not try to learn all of Vim in a weekend. Pick two or three commands each day, use them until you do not think about them, and then add more. This track is arranged that way: modes first, then motions, then operators, and each lesson ends in tasks that check your key sequences against a real editor, so you find out right away whether you got it.

#### Keep Insert sessions short

One habit pays off immediately: treat Insert mode as a brief excursion. Press `i`, type the text you came for, and press `Esc`. Resist the urge to stay there and use the arrow keys to fix a mistake three words back. Instead, press `Esc`, jump to the mistake with a motion, fix it, and carry on. Three reasons follow. Undo works in useful chunks. The dot command (`.`, which repeats your last change) replays the whole thing, which you will use constantly. And you spend most of your time in the mode where your hands are fastest.

#### Setting up so that it sticks

If you have not yet installed Neovim, use your system's package manager (`brew install neovim` on macOS, `sudo apt install neovim` or a release tarball on Linux, and similar elsewhere). The lessons in this track are written for version 0.10, and the labs run that exact version. Check yours with `nvim --version`; a build a little older or newer behaves almost the same for everything in this lesson. `:checkhealth` runs a set of self-diagnostics and is the first thing to try when something seems broken.

To practise outside the labs, open a real file you care about and force yourself to do the small things with the new keys: add a semicolon with `A;<Esc>`, replace a word with `cw`, open a line with `o`. A good test of progress is to catch yourself reaching for the mouse or the arrow keys and ask which Normal-mode command would have done it.

#### What you can check yourself

The lab for this lesson opens a real, headless Neovim, a copy with no screen. You send it keys exactly as you would type them and then read its state back. First you watch the modes change. Then you write key sequences that fix a line and replace a word, and the check runs your keys through the editor and compares the result. The harder task uses Visual block mode to comment out three lines, in few enough keys that typing the comment three times would not fit. By the end you will have used Normal, Insert, Visual and Command-line modes, and you will know what each one is for.
