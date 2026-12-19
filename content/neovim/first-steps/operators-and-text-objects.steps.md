## 1
### Verb, then noun

Put the cursor on a word and press `d`. Nothing seems to happen: no character disappears, no mode label appears. The editor has gone quiet because it is waiting. You have told it the **verb** (delete), and it needs the **noun** (delete *what*?). If you now press `w`, the word is deleted. If you press `$`, everything to the end of the line goes. If you press `Esc`, the verb is cancelled and nothing is lost.

That waiting state is called **operator-pending mode**, and it is the key to the whole lesson. The first box in the diagram is you; the second is the operator, a command that wants a target; the third is the motion or object that provides the target; and the fourth is the changed text. Once you see an edit as *operator + target*, you stop memorising commands and start composing them.

#### Why this is a good design

Most editors offer a menu of editing commands: delete word, delete line, delete to end of line, delete paragraph, copy word, copy line, and so on. If an editor has ten verbs and twenty targets, a menu needs two hundred entries. Neovim needs thirty. The verbs and the targets are independent, so every verb works with every target, including ones you have not tried yet. That is why the previous lesson was about motions: **every motion you know is already a target for every operator you learn.**

#### The operators

These are the ones to learn first:

```text
d    delete (and keep the text, so that you can paste it: this is "cut")
c    change: delete, then start Insert mode
y    yank: copy, without changing the text
>    indent    (shift right)
<    unindent  (shift left)
=    re-indent using the filetype's rules
gu   make lowercase
gU   make uppercase
g~   toggle case
gq   format (rewrap) text to the 'textwidth'
```

Some have a single-letter shortcut for a very common target. `D` is `d$` (delete to the end of the line). `C` is `c$`. `x` is `dl` (delete a character), `X` is `dh`, `s` is `cl` and `S` is `cc`. They are not special commands, only shorter ways to say sentences you would say all the time. If you forget one, the long form always works.

#### With a motion

Here is the sentence form with a motion as the noun. Try each on the line `one, two, three` with the cursor at the start:

```text
dw     delete up to the next word               ->  ", two, three"
dt,    delete until the comma (not the comma)    ->  ", two, three"
df,    delete through the comma                  ->  " two, three"
d$     delete to the end of the line             ->  ""
cw     change the word                           ->  type, then Esc
y$     copy to the end of the line
>j     indent this line and the one below
```

Notice how `dt,` and `df,` differ only in the motion. This is where the previous lesson's *exclusive* and *inclusive* motions earn their keep. `t` is exclusive, so the comma stays; `f` is inclusive, so the comma goes with it. `dj` is different again: `j` is linewise, so `dj` deletes two *whole lines*, not part of them.

#### Counts

A count can go before the operator, before the motion, or both. `d3w` deletes three words. `3dw` does the same. `2d3w` multiplies and deletes six. Use whichever feels natural; most people put the count in front of the motion.

#### Where does the text go?

When you delete or change, the text is not destroyed: it goes into a **register**, and `p` pastes it after the cursor (`P` before). That is how Vim does cut and paste. Yanking puts text in a register too, but it also keeps it in a special register `0` that later deletions do not overwrite. A later lesson covers registers properly; for now, if a paste does something you did not expect, it is usually because a delete happened after your yank. The next module covers this properly, with a lab that shows each register.

## 2
### Operators, motions and text objects

Motions only cover text from the cursor *onwards*. Often what you want to change is *around* the cursor: the word you are inside, the string you are in the middle of, the function arguments between two brackets. For that Vim has **text objects**. A text object describes a chunk of text by its structure, and it works from anywhere inside it.

Text objects always come in pairs, and the second key says which kind. They are typed after an operator (or in Visual mode):

```text
i{thing}   the "inner" thing: the content, without the surrounding delimiters
a{thing}   "a" thing: the content and its delimiters (and sometimes whitespace)
```

Here are the common things:

```text
w    word            W    WORD (space-delimited)
s    sentence        p    paragraph
"    double quotes   '    single quotes    `    backticks
(  or  b             parentheses
{  or  B             braces
[                    square brackets
<                    angle brackets
t                    an HTML or XML tag pair
```

So `ciw` is "change inner word", `daw` is "delete a word" (the word plus a space), `ci"` is "change what is inside the quotes", `di(` is "delete the contents of the brackets", `dap` is "delete a paragraph", and `cit` is "change what is inside this tag".

#### Inner versus around

The difference is exactly the delimiters. On `say("hello world")` with the cursor anywhere inside the quotes:

```text
ci"    ->  say("|")           the quotes stay, and you type the replacement
ca"    ->  say(|)             the quotes go too, and any trailing space
```

Use **inner** when you are replacing the content and the structure should stay: `ci"` to change a string, `ci(` to change arguments, `cit` to change the text of a tag. Use **around** when you are removing the thing completely: `daw` to remove a word without leaving a double space, `da,`-style cleanup of a list item, `dap` to take away a paragraph and its blank line.

The difference between `iw` and `aw` shows well on `one two three` with the cursor on `two`. `diw` leaves `one  three` with two spaces. `daw` leaves `one three`, because "a word" includes one adjacent space.

#### They work from inside, and sometimes from before

You do not have to put the cursor at the start. Anywhere between the delimiters is fine. If the cursor is **before** the quotes on the same line, `ci"` looks forward for the first pair and uses it. That is why the lab's first task is just `ci"bye<Esc>`: the cursor starts at column 1, before the quotes, and still works. In the version used by this course's labs (0.10.4) brackets behave the same way, and `ci(` finds a pair ahead on the line. Older Vim builds needed the cursor inside the pair, so if a text object does nothing on another machine, move onto the bracket first with `f(`. It costs one key and works everywhere. The second task does exactly that.

Nested brackets are handled by counting. In `foo(bar(1), 2)` with the cursor on the `1`, `di(` deletes the `1`. `d2i(` goes out one level and deletes `bar(1), 2`. That `2` is not a separate trick; it is just the count, meaning "the second enclosing pair".

#### Tags

`it` and `at` work on HTML and XML. Take `<li>two</li>`: `cit` changes `two`, and `dat` deletes the whole element including its tags. They respect nesting, so on `<a><b>x</b></a>` with the cursor on `x`, `dit` removes `x` from `<b>`, and `d2it` goes out one level. The harder lab task uses it to change the text of a list item in a few keys.

#### Multi-line blocks

The same objects work across lines. `ci{` with the cursor inside a function body replaces the whole body. `dip` removes a paragraph of code without removing the blank line; `dap` takes the blank line too. If the contents of a pair are on their own lines, Neovim keeps the delimiters on their own lines and removes only the inside, which is usually what you want when you are replacing a block.

#### Why people love `ciw` and `ci"`

You will use a handful of these sentences all day: `ciw`, `ci"`, `ci(`, `cit`, `dap`, `yap`. The reason is not that they are clever. It is that they do not depend on where in the object the cursor is, so you do not have to position precisely first. You just need to be *somewhere* in the thing, and name it.

## 3
### Lines and counts

The third step in the diagram is the shortcut that makes the sentence shortest: type the operator **twice** and it acts on the **whole line**.

```text
dd     delete the line
cc     change the line (keeps the indentation, then Insert mode)
yy     yank the line
>>     indent the line
<<     unindent the line
==     re-indent the line
gUU    upper-case the line      (or  gUgU)
guu    lower-case the line
g~~    toggle case on the line
gqq    reformat the line
```

This is not magic. Each is the operator followed by the motion "this line", which Vim lets you spell by repeating the operator letter. And because counts work everywhere, `3dd` deletes three lines, `5>>` indents five, and `d3j` deletes the current line and three more (because `j` is linewise).

`cc` behaves the way you want when editing code: it removes the text of the line but keeps the indentation (Neovim turns `autoindent` on by default), so you can type the replacement straight away. In a fresh Neovim with no configuration, `>>` produces a real tab character, because Neovim's default `shiftwidth` is 8 and `expandtab` is off. In your own configuration you will set those to taste.

#### The dot command

One more key rounds out the operators, and it has more effect on speed than any other: `.` **repeats the last change**. The "last change" is the whole sentence: an operator with its motion or object, or a whole stretch in Insert mode.

```text
dw      delete a word
.       delete the next word, the same way
..      and two more
```

On `a b c d e f`, typing `dwdw..` leaves `e f`. Now think about what that means for a task such as "change every `foo` to `bar`": do `ciwbar<Esc>` once, move to the next one, and press `.`. The sentence is stored and replayed. This is why Vim users like sentences made of one operator and one object: `ciw` repeats cleanly. A change made by moving the cursor around in Insert mode would not. Keep that in mind when you choose between two ways of doing the same edit. The shorter and cleaner one to repeat is almost always better.

#### Visual mode is the same grammar, backwards

In Visual mode you select first and then type the operator, so the order is noun then verb. `viwd` selects the inner word and deletes it, exactly like `diw`. The text objects work in Visual mode too and *extend* the selection each time you repeat them: `viw` selects a word, `ip`, `i(` and `i"` grow outwards. Choose whichever order you like. People who think "this thing, delete it" prefer Visual; people who think "delete this thing" prefer operators. The advantage of operators is that they repeat with `.` and take counts, while Visual mode lets you see the selection before you commit. Many people use Visual when they are unsure and operators when they are certain.

#### A mental checklist

When you need to make an edit, ask three questions: What do I want to do? (the operator). To what? (the motion or object). How many times? (the count). If the answer to the second question is "the thing I am inside", you want a text object. If it is "from here to there", you want a motion. If it is "this line", double the operator. That is the whole grammar.

In the lab, each task is a sentence: change a quoted string, empty an argument list and change the text inside a tag. The checks run your keys through a real editor and compare the buffer, so you find out at once whether the sentence meant what you intended. In the next module you will add registers, search and substitution, the dot command in earnest, and macros, and the grammar you have learned here is what all of those build on.
