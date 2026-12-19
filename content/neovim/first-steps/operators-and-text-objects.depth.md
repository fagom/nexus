## The grammar, stated precisely

An operator command in Normal mode has this shape: `[count] operator [count] motion-or-object`. When you type the operator, Neovim enters operator-pending mode and waits for a motion or text object. It then computes the region the target covers, applies the operator to it, and leaves the cursor in a defined place. Three details of that process explain nearly every surprise.

**First, the region has a type**, charwise, linewise or blockwise, taken from the motion (see the previous lesson). A linewise motion such as `j` makes the operator work on whole lines. **Second, the cursor ends in a predictable place**: after `d` it is at the start of the deleted region, after `y` it goes to the start of the yanked region (so `yiw` leaves you at the start of the word), after `c` you are in Insert mode where the text used to be. **Third, the operator records itself for repeat.** The `.` key replays the last *complete* change, with its count and target, which is why the shape of a command matters.

## Registers, briefly

Every `d`, `c`, `y`, `x` and `s` stores text in a register. By default, the unnamed register `""` receives the most recent of these, which is what `p` pastes. A yank also fills register `0`, and register `0` is *not* overwritten by deletes. That is the cure for the classic surprise: yank a word, delete a different word, paste, and get the deleted word. The cure is `"0p`, which pastes register `0`. Small deletes (less than a line) also go to the "small delete" register `"-` and larger ones shift through `"1` to `"9`. Using a named register, such as `"ayiw` to yank into `a`, avoids all the competition. The whole story takes a lesson of its own, in the next module.

## Text objects are defined by the editor, and they are extensible

The objects in this lesson are built into Neovim, and the definitions matter at the edges. A *word* is defined by the `iskeyword` option. A *sentence* ends at a full stop, question mark or exclamation mark followed by whitespace. A *paragraph* ends at a blank line (one with no characters at all; a line of spaces is not blank for this purpose). Tags are found by simple matching of `<name>` and `</name>`, which is why `it` can struggle with malformed or unusual HTML and with `<` characters inside JavaScript strings. Plugins add objects of their own. Plugins built on tree-sitter define "function", "class", "argument" and "block" by parsing the code, which is far more reliable than counting brackets; a later module on tree-sitter returns to this.

## Decisions and trade-offs

**Operator or Visual mode.** Operators repeat with `.` and take counts, and are shorter. Visual mode lets you see what you are about to change, which is worth the extra key when the target is awkward or the file is unfamiliar. A sensible practice is to use operators for the objects you know well (`ciw`, `ci"`, `dap`) and Visual when you have to adjust the boundary by hand. Visual mode also has a block variant (`Ctrl-v`) with no operator-only equivalent, and is the natural tool for column edits.

**Inner or around.** `i` is for replacing content while keeping the structure; `a` is for removing the item. When the item is in a list, `a` often removes the separator too, leaving a tidy list: `daw` on one word of a sentence leaves single spaces, while `diw` leaves two. If you remember only one rule, remember that `c` pairs with `i` and `d` pairs with `a`, most of the time.

**Precise versus forgiving targets.** `ci"` forgives where you are on the line. `f"` followed by an operator is more precise but costs a key. In practice, take the forgiving form unless the line has several strings and you need a particular one, in which case move first.

**How much to learn.** There are dozens of operator-and-object pairs, but you will use only about ten. Learn those until they are automatic before adding anything. A smaller vocabulary used fluently beats a larger one looked up.

## How it fails

The common failures are quiet. **Wrong target**: `ci(` on a line with two bracket pairs works on the pair that encloses the cursor or, when none does, the first one ahead, and it is easy to act on the wrong one; check with `u` and use `f(` to choose. **A text object that finds nothing**: on a line with no quotes, `ci"` does nothing, and the next keys you type are then interpreted in Normal mode, which can edit text you did not mean to. If a command seems to have failed, press `u` before doing anything else and look at what changed. **Count confusion**: `d3w` deletes three words but `d3j` deletes four lines (the current one and three below), because `j` is linewise and includes the line you are on. **Dot repeating something different from what you think**: `.` repeats the whole last change, so if the last change was `A;<Esc>` it appends a semicolon, not "the last motion". And **operators that leave the cursor somewhere unexpected**: after `>>` the cursor is on the first non-blank of the line, and after `gUiw` it returns to the start of the word. None of these is dangerous because undo is cheap, but they explain why careful users glance at the result before moving on.

## In production

For day-to-day work the productive pattern is small sentences that you can repeat: `ciwfoo<Esc>` on the first occurrence, then `n.` or `j.` on the next. When a codebase has long lines of mixed brackets and quotes, text objects are what keep refactors quick: change the contents of a call, delete an argument, replace a string literal, all without touching the mouse. When reviewing a pull request locally, use `yap` and `dap` to move blocks around, and `gq` to rewrap comments and commit messages. For teams, the thing to agree on is the formatting. Indentation operators like `>` and `=` depend on `shiftwidth`, `expandtab` and the filetype's indent rules, and `.editorconfig` plus a formatter in CI keeps those consistent no matter who edits with what. On a server with a bare `vi`, most of these still work: operators, motions and the basic text objects such as `iw`, `i"` and `i(` have existed for decades. Tag objects and some extras are newer, so check before relying on them on a minimal system.

## Interview angles

An interviewer watching you edit live will notice whether you compose or repeat. Show composition: "change inside the quotes" rather than navigating character by character. If asked how you would do a repetitive edit across many places, mention `.` for the next occurrence, a count or `:normal` for a range, a macro for multi-step edits, and `:s` for pattern-based edits, and say when you would choose each. Be ready to explain the difference between an operator and a motion, and between inner and around, in one sentence each. For design questions about tools, you can describe the operator-motion grammar as an example of orthogonal design: a small number of independent pieces combined freely, with the resulting commands not all enumerated in advance.
