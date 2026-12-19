## 1
### Characters, words and lines

Think of a **motion** as a small question you ask the editor: "where is the next word?", "where does this line end?", "where is the bracket that matches this one?" Each motion moves the cursor to the answer. In Normal mode you will use motions for most of what you do, and later every operator in the next lesson will borrow them, so time spent here is paid back many times.

Start with the simplest. The four home-row keys move one step:

```text
h   left        l   right
j   down        k   up
```

They look odd at first (why those keys?) but they sit under your right hand without moving it, and that is the point. The arrow keys also work, but every trip to them takes your hand off the home row. A good way to build the habit is to stop using arrows for a week. Even then, do not lean on `hjkl` for long distances. Pressing `l` twenty times is the beginner's mistake; the rest of this lesson is the cure.

#### Words

Moving by word is the first big step up. Take the line `total = price * (1 + tax)`, with the cursor at the start:

```text
w   start of the next word          total  ->  =
b   start of the previous word
e   end of the current/next word
ge  end of the previous word
```

What counts as a word? In Neovim, a **word** is a run of letters, digits and underscores, *or* a run of other punctuation, with anything else (spaces, a change between the two kinds) as the boundary. So `price` is one word, `(` is a word of its own, and `foo.bar` is three words: `foo`, `.` and `bar`. That surprises people, and it is why `w` sometimes seems to move "too little" through code.

The capital versions ignore that rule. A **WORD** is anything separated by spaces. `W`, `B`, `E` and `gE` work like `w b e ge` but treat `foo.bar(baz)` as a single WORD. In the lab you will see the difference: the same line, two `w` presses versus two `W` presses, and a different cursor position at the end.

Which should you use? Use `w` when the text between you and the target is made of ordinary words. Use `W` when you want to hop over a long identifier or a path in one go. If neither lands where you want, there are better tools later in this lesson.

#### Lines

Within a line:

```text
0    column 1, the very start of the line
^    the first character that is not a space or tab
$    the end of the line
g_   the last character that is not a space
```

`^` is the one to remember for code, because lines are indented and you usually want the text, not the margin. In the diagram, the second box, `line`, is this idea: a line is a unit with a start and an end, and you can jump to either.

Two more are worth a moment. `+` and `-` go to the first non-blank character of the next and previous line. And if you have long lines that wrap on screen, `j` and `k` move by *real* lines, skipping all the wrapped pieces; `gj` and `gk` move by *screen* lines instead, which is usually what you expect when reading prose.

#### A detail that is specific to Neovim

When you move to another line with `j`, `k`, `G` or `gg`, where does the cursor land horizontally? In Neovim it tries to stay in the **same column** (an option called `startofline` is off by default). Vim, depending on version, may snap to the first non-blank instead. This matters for the first lab task. The buffer ends with `    return subtotal * (1 + tax)`, which is indented four spaces. Press `G` from column 1 and you land at column 1 of the last line, which is a space. One `w` from there moves to `return`, and a second to `subtotal`. That is why the answer is `Gww`, not `Gw`. If you ever doubt where you are, `:echo col('.')` prints the column, and the lab prints `e.cursor` for the same reason.

## 2
### Find, paragraph, file, bracket

Words and lines get you around a few dozen characters. For bigger jumps you want motions that jump to *something specific*.

#### Find a character on the line: f, t, ; and ,

Look at `connect(host, port, timeout)` with the cursor at the start. To reach the `p` of `port` you can type `fp`, which finds the first `p` on the line. To reach the first comma you type `f,`, and `;` then carries on to the next one. Four commands cover the idea:

```text
f{char}   move onto the next {char} on this line
F{char}   move onto the previous {char}
t{char}   move to just BEFORE the next {char}
T{char}   move to just AFTER the previous {char}
;         repeat the last f/F/t/T in the same direction
,         repeat it in the opposite direction
```

Read `t` as "till". `t,` runs the cursor up to, but not onto, the next comma. That distinction is small and extremely useful once you start deleting: `dt,` deletes everything up to the comma and leaves the comma, where `df,` would take it too. After `t`, pressing `;` does not get stuck: it jumps on to the next occurrence, as you would hope.

These commands only look at the current line. That limit is a feature: with `f` you can name a target in two keystrokes and be sure it is the one on *this* line, so you rarely need a count. For a character that appears several times, press `;` until you arrive, or give a count (`3f,` goes to the third comma).

#### Blocks of text: paragraphs and sentences

```text
}   to the next blank line (the end of this paragraph)
{   to the previous blank line
)   to the next sentence start
(   to the previous sentence start
```

In code a "paragraph" is simply a group of lines separated by blank lines, which often means a function, a block of imports or a group of related statements. Pressing `}` repeatedly hops through those blocks. In prose, `)` and `(` skip by sentence.

#### The file and the screen

```text
gg     first line of the file
G      last line of the file
42G    line 42 (also  :42  and  42gg)
H      top line shown in the window
M      middle line shown
L      bottom line shown
Ctrl-d half a screen down      Ctrl-u half a screen up
Ctrl-f a whole screen down     Ctrl-b a whole screen up
zz     scroll so the cursor line is in the middle (zt: top, zb: bottom)
```

Notice what these have in common: they are *positions*, and you can name them with one or two keys. Experienced users hardly ever hold `j` and watch the screen scroll. They jump near the target (`}` or `Ctrl-d`) and then close in with a word or find motion. `zz` is useful straight after a big jump, because the target is centred and you can see the code around it.

#### Matching pairs with %

Place the cursor on a bracket and press `%`: it jumps to its partner. It understands `( )`, `[ ]` and `{ }`, and also things like C comments and `#if`/`#endif` pairs. From the opening bracket of `sum(i.price for i in items)` you land on the closing one, however long the contents. The harder lab task is exactly that: from the top of the file, `j` goes to line 2, `f(` finds the bracket, and `%` crosses to its partner. Four keys.

If the cursor is not on a bracket, `%` looks forward on the line for the next one and then jumps to its match. That small convenience means `%` often works even when you did not position the cursor precisely.

#### Where did I come from?

Every large jump is remembered in the **jump list**. After `G` or a search or a `%`, press `Ctrl-o` to go back to where you were, and `Ctrl-i` (the same as Tab) to go forward again. It works like a browser's back button and is one of the quiet reasons Neovim is comfortable for exploring a codebase. A later lesson covers marks and the jump list properly.

## 3
### Say how many

Every motion in this lesson accepts a **count**, a number typed before it. The cursor moves as if you had pressed the key that many times:

```text
3w     three words forward
5j     five lines down
2}     two paragraphs on
2f,    to the second comma on the line
10G    line 10
```

Counts are the reason a long move is three keys and not thirty. If the target is eight lines down, `8j` is much cheaper than eight presses of `j`, and much less error-prone. The one trick is knowing how many lines to say. The simple answer is to let Neovim count for you: turn on relative line numbers with `:set number relativenumber` and every line is labelled with its distance from the cursor. You glance at the number next to your target and type it, then `j` or `k`. That setting has an important place in nearly every Neovim setup for exactly this reason. You will build it into your own configuration in the Lua modules.

#### Motions have shapes

There is one piece of theory to take with you, because the next lesson depends on it. Motions come in three shapes:

- **Exclusive** motions act up to, but not including, the character where the cursor ends. `w`, `b`, `t` and `}` are of this kind.
- **Inclusive** motions include the character where the cursor ends. `e`, `f`, `$` and `%` are of this kind.
- **Linewise** motions act on whole lines, however far along each line the cursor lands. `j`, `k`, `G` and `gg` are of this kind.

You cannot see the difference by moving the cursor, but you can see it the moment you put an operator in front. `dw` deletes up to the start of the next word (exclusive), `de` deletes through the end of the current word (inclusive), and `dj` deletes two whole lines (the current one and the next), because `j` is linewise. Hold on to that: it will make operators feel predictable instead of arbitrary.

#### Choosing a motion

Beginners ask which motion is "best". There is no single answer, but a rough order of thinking works well:

1. Is the target on this line? Use `f`/`t` for a specific character, `w`/`e` for a nearby word, `0`, `^` or `$` for the ends.
2. Is it a bracket or a structure? Use `%`, or paragraph motions `{` and `}`.
3. Is it far away? Jump near it first (`G`, `gg`, a line number, `Ctrl-d`, or a search from a later lesson) and then use 1.
4. Never repeat `h`, `j`, `k` or `l` more than a few times; give a count or choose another motion.

#### Practice that sticks

Fluency with motions is physical, like typing. The best exercise is to open code you know and navigate it without arrow keys or the mouse, saying to yourself which motion you are using. Aim to arrive on a specific target in the fewest keys: that is the game the lab plays. Its tasks give a **key budget**, and the check counts your keystrokes (a special key such as `<Esc>` counts as one), so a sloppy `jjjjjw` fails where `Gww` passes. The budget is not there to be cruel; it trains you to look for the better motion.

By the end of this lesson you should be able to move across a line by word and by character, jump to any visible text with `f`, `t` and the screen motions, cross a block with `}` and `%`, and say how many with a count. In the next lesson those same motions become the targets of operators, and that is where editing begins to feel quick.
