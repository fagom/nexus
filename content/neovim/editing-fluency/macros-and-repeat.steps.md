## 1
### q, keys, q

You have a list of fruit, one per line, and you want each wrapped in double quotes and followed by a comma, so it can go into code. For one line you know exactly what to do: go to the start, type a quote, go to the end, type a quote and a comma. For a hundred lines, you do not want to do it a hundred times.

A **macro** is Neovim's answer. You perform the edit once while the editor *records* every key you press, and then you replay the recording as many times as you like. The diagram has four boxes for the idea: you, the record command `q`, the register that stores the keys, and the replay.

```text
qa      start recording into register a   (the bottom of the screen shows "recording @a")
...     do the edit as you normally would
q       stop recording
@a      replay the keys stored in register a
```

Any letter works as a register name (`a` to `z` are the usual choices). Let's follow the example. The buffer has three lines, `apple`, `banana`, `cherry`, with the cursor on the first.

```text
qa           start recording into a
0            go to the start of the line
i"<Esc>      insert an opening quote, leave Insert mode
A",<Esc>     append a closing quote and a comma at the end of the line
j            move down to the next line
q            stop
```

Line 1 is now `"apple",` and the cursor is on `banana`. Now play it back for the remaining two lines with `2@a`. The result is the three quoted lines, and the whole job took one recording and four keys of replay. Those are exactly the keys the first lab task asks for.

#### What a macro actually is

A macro is not a special object. It is **text in a register**: the keys you pressed, written down. After the recording above, `:reg a` shows something like `0i"^[A",^[j`, where `^[` is how the Escape key appears. You can inspect it, paste it into a buffer with `"ap`, fix a typo in the text, and pull it back into the register with `"ayy`. Or you can set it from the command line: `:let @a = '0i"' . "\<Esc>" . 'A",' . "\<Esc>j"`. Because it is only a register, everything from the registers lesson applies. Recording into a capital letter, `qA`, **appends** to the register instead of replacing it, which lets you extend a macro you recorded earlier.

#### Playing back

```text
@a     play register a
@@     play the register you played last
5@a    play it five times
@:     repeat the last Ex command (a different thing, but the same idea)
```

A count is the quickest way to run a macro down a list, and a macro is also undone **as one step**: after `3@a`, a single `u` removes all three runs. That makes it safe to experiment, because if the result is wrong you can press `u` once, fix the macro, and try again. The lab prints the lines after each step so you can see this.

#### Recording well

Everything you press is recorded, mistakes too. If you press a wrong key while recording, the macro contains the wrong key, and so will every replay. The usual remedy is not to try to undo inside the recording: stop, `u` the changes, and record again. Because recording is cheap, re-recording is better than patching. Keep each macro short and do a dry run on one or two lines before you play it on all of them.

## 2
### @a, @@ and counts

A macro that works once is not necessarily a macro that works a hundred times. The difference is **where each run starts**. The first run starts wherever the cursor was when you pressed `qa`. The second starts wherever the first ended. For the macro to work on line after line, the end of one run must leave the cursor exactly where the next one begins.

That gives three rules for a repeatable macro.

**Rule 1: start from a fixed position.** Begin with a motion that puts the cursor in a known place, whatever the previous state was. `0` (the start of the line) and `^` (the first non-blank character) are the usual ones. For a macro that is based on content, use a search or a find instead: `/foo<CR>` goes to the next `foo` and does not depend on where you were.

**Rule 2: do the edit in terms of structure, not counts of characters.** `w`, `f,`, `ci"` and `$` work whatever the length of the line. `llllllll` only works when the text happens to be that long. If lines differ, your macro must be written with motions that adapt.

**Rule 3: end where the next run starts.** To work down a list, the last key is `j` (or `+`, or `0j`). To work on matches, it is `n`. For the quoting macro in the last step, the final `j` moves from `apple` to `banana`.

#### Failure stops the macro

If any command in a macro **fails**, the whole playback stops. A `j` on the last line fails, a search with no match fails, a text object that finds nothing fails, and an `f` for a character that is not there fails. This is very useful. It means `100@a` on a list of ten lines does not harm anything: it runs ten times and then, when `j` fails on the last line, the remaining 90 repetitions are cancelled. You can say "do this as many times as it will" simply by choosing a large count. The lab uses `3@a` on five lines and then prints the result.

There is one catch. Searches **wrap around** the end of the file by default (the option `wrapscan` is on), so a macro that ends with a search never runs out of matches. It goes round and round, appending to matches it has already changed. For example, take a file with three `foo` lines and a macro that searches `/foo` and appends `!`. Run as `5@a`, it visits the lines more than once, and one of them ends with `!!!`. If you want a search-based macro to stop at the end of the file, run it after `:set nowrapscan`, or choose a count that matches the number of lines, or use `:g`, which does not have this problem.

#### The self-calling macro

Because failure stops everything, a macro can call itself, and then it repeats until something fails. That is the **recursive macro**, and it is how you run a macro "to the end of the file" without counting lines:

```text
qaq              empty register a first (record nothing)
qa               record again
0i- <Esc>j       the work, ending with the move to the next line
@a               call register a (which is empty now, but will not be soon)
q                stop recording
@a               run it: it does the work, then calls itself, and so on until j fails
```

The reason for the first step, `qaq`, is subtle. While recording, the register still holds its *old* contents, and `@a` inside the recording would run them. Emptying `a` first means that `@a` during the recording does nothing. When you later replay, `@a` calls the finished macro. On a five-line buffer, the result is every line prefixed with `- `, and playback ends by itself when the last `j` fails. That is the harder lab task, in 18 keys or fewer.

#### Macros and other places to run them

A macro can run on any range of lines with `:normal`, and on matching lines with `:g`:

```text
:%normal @a              run register a on every line (each starting at column 1)
:'<,'>normal @a          run it on the selected lines
:g/TODO/normal @a        run it on every line containing TODO
:argdo normal @a | update    run it in every file in the argument list, then save
```

`:normal` starts each run at the start of the line it is applied to. That removes the need for `0` at the start of the macro and for `j` at the end, which makes macros simpler to write.

## 3
### Recursion and :normal

Macros are the most flexible tool for repetition, but they are not always the best. The skill is to choose among the tools, and the diagram's third box, "Scaling up", is about that choice.

#### Four ways to repeat, compared

1. **A count.** `5dd`, `3w`, `10x`. Use it when the same command is repeated a known number of times.
2. **The dot command.** `.` repeats the last *change*. Use it when one small edit has to happen in several places that you navigate to yourself, for example `ciwfoo<Esc>` then `n.` `n.` to change matches one at a time.
3. **`:normal`.** `:%normal A;` or `:2,4normal I// ` applies a few keys to a range of lines. Use it when the same simple edit applies to each line and you can say which lines. In the lab, `:2,4normal I// ` prefixes lines two to four with a comment marker, with no recording at all.
4. **A macro.** Use it when the edit has several steps, or depends on the content of the line, or you want to see it work on one line before you scale it up.

And there is a fifth: **substitute** (`:s`), which is the right tool when the change is a pattern in the text and no motion is involved.

A decent rule of thumb: if you can say the whole job as one sentence with a pattern in it, use `:s`. If you can say it as one command repeated on lines, use `:normal`. If you must press different keys on each line, record a macro.

#### `:normal` in detail

`:normal {keys}` executes the keys as if you typed them in Normal mode. It works with a range, so `:2,4normal I// ` runs `I// ` once on each of lines 2, 3 and 4 (the cursor starts at column 1 of each line). The keys are typed as text, so how do you include a special key like `Esc`? You rarely need it: if the command ends in the middle of Insert mode, `:normal` finishes the insert for you. When you need other special keys, press `Ctrl-v` and then the key to insert it literally in the command line, or use `:execute "normal ..."` with `"\<Esc>"` in a string.

`:normal` also respects your mappings. If you have remapped a key, `:normal` uses the mapping, which can give odd results. `:normal!` ignores mappings and uses the built-in meaning, which is almost always what you want in a script.

#### Editing a macro

When a macro is nearly right, you can fix it without re-recording. Put the register into the buffer, edit it as text, and take it back:

```text
:put a            paste register a on a new line below (as text)
(edit the line)   fix a key, add one, delete one
0"ay$             yank the line, without the newline, back into register a
dd                delete the helper line
```

Special keys appear as `^[`, and you type them with `Ctrl-v Esc`. This sounds fiddly, but it is much faster than re-recording a long macro to fix one detail. Another way to build a macro is to write it as text in the first place, copy it into a register and run it; some people keep a library of useful macros in a file for exactly this reason.

#### Where macros go wrong

If a macro "worked on the first line and then did something strange", suspect these in order:

- It started from the wrong place (no `0` or `^`).
- It used a count of characters (`lll`) where the lines differ in length.
- It relied on something that changes (a search match, a mark, a register) that is not the same on the next line.
- A command inside it fails on some lines, which stops the playback early. That is not always a bug, but know it.
- It was recorded with a mapped key that no longer behaves the same.

A good diagnostic is to run it once at a time with `@a`, look at the result, and press `@@` again. Because undo reverses one playback as a single step, you can step forward and back through the effect on each line.

#### The edit you end up with

The pattern to remember is "record one, run many". You prove the macro on one line, run it with `@@` or a count on a few more, and then, if you are confident, let it loose with a large count or the self-calling form. If you are unsure, use `:normal` for the simple cases, and a substitute when the change is a pattern.

The lab for this lesson lets you do each of these in a real editor. You record `qa0i- <Esc>jq` and print register `a` so you can see the keys as text, you replay with `@a`, `@@` and `3@a`, and you apply keys to a range with `:normal`. The tasks then ask you to build the quoting macro, to prefix a range without any macro, and, in the harder task, to write the macro that calls itself and stops by itself when it reaches the end.
