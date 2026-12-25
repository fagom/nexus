---
title: Tell the taxi where to go
level: beginner
minutes: 9
summary: "You don't tell a taxi driver \"left, straight on, straight on, straight on, right\". You say \"to the station\". Arrow keys are the first. Motions are the second: to the next word, to the bracket, to the third comma. Ten of them are enough for nearly everything."
outcomes:
  - Move by words, within a line and in the file
  - Jump to a particular character
  - Repeat movements with a number
  - Choose the shortest way
key_points:
  - Name the destination, not the way.
  - "w b e for words, 0 ^ $ for the line, gg G for the file."
  - "f and t jump to a character, ; repeats it."
  - "% jumps to the matching bracket."
  - Every motion you learn will later work with every operator too.
references:
  - {kind: docs, title: "Moving around", url: "https://neovim.io/doc/user/usr_03/", source: Neovim, minutes: 15, why: "All the basic movements with small drawings."}
  - {kind: docs, title: "Cursor motions", url: "https://neovim.io/doc/user/motion/", source: Neovim, minutes: 20, why: "The complete reference. For looking up what exactly a word is."}
  - {kind: article, title: "Learn Vim For the Last Time", url: "https://danielmiessler.com/blog/vim", source: Daniel Miessler, minutes: 25, why: "A well-known introduction that treats the keys as a language right from the start."}
interview:
  - q: What's the difference between w and W?
    level: beginner
    a: "With a lowercase w, a word is a sequence of letters, digits and underscores, punctuation counts separately. With W, everything between spaces is one word. In user.name, w stops three times, W jumps over all of it. The same goes for b, e and for the text objects."
  - q: How do you get to line 120 quickly?
    level: beginner
    a: "120G or :120. With relative line numbers, for nearby lines, for example 12j, because the number's shown at the edge. And if I know what's there, I search with a slash, that's usually even quicker."
---
You get into a taxi. Do you say: "Straight on. Straight on. Straight on. Left. Straight on"?

You say: **"To the station."**

Holding down an arrow key is the first. A **motion** is the second: you name the destination, and the cursor's there.

## In small steps: h j k l

`h` left, `j` down, `k` up, `l` right. Your fingers are on them already.

(The `j` looks a bit like an arrow pointing down.) These four are for one or two steps. If you press `j` for the eighth time, there was a better motion.

## In a line

:::slides
title: "price = total * rate"
frames:
  - title: "Start"
    text: "The cursor's on `p`."
    viz:
      - {type: array, values: [p,r,i,c,e,"␣","=","␣",t,o,t,a,l,"␣","*","␣",r,a,t,e], pointers: {cursor: 0}, index: false, tones: {0: active}}
  - title: "w: to the next word"
    text: "The equals sign is a word by itself."
    viz:
      - {type: array, values: [p,r,i,c,e,"␣","=","␣",t,o,t,a,l,"␣","*","␣",r,a,t,e], pointers: {cursor: 6}, index: false, tones: {0: dim, 6: active}}
  - title: "w again, then e: to the end of the word"
    text: "`w` goes to `t`, `e` to `l`."
    viz:
      - {type: array, values: [p,r,i,c,e,"␣","=","␣",t,o,t,a,l,"␣","*","␣",r,a,t,e], pointers: {cursor: 12}, index: false, tones: {8: dim, 12: active}}
  - title: "$: to the end of the line"
    text: "However long it is."
    viz:
      - {type: array, values: [p,r,i,c,e,"␣","=","␣",t,o,t,a,l,"␣","*","␣",r,a,t,e], pointers: {cursor: 19}, index: false, tones: {19: active}}
  - title: "b: back by one word. 0: right to the front"
    text: "`b` to `r`, `0` to `p`."
    viz:
      - {type: array, values: [p,r,i,c,e,"␣","=","␣",t,o,t,a,l,"␣","*","␣",r,a,t,e], pointers: {cursor: 0}, index: false, tones: {16: dim, 0: active}}
:::

`^` goes to the first character that isn't a space. With indented code, that's usually what you want instead of `0`.

And capitals are the larger variant again: `W`, `B`, `E` regard everything between two spaces as **one** word. `user.name,` is four steps with `w`, one with `W`.

## To a particular character

**`f` and a letter**: jump to the next one in this line. `t`: to just **before** it (*till*).

:::compare
title: "connect(host, port, timeout), cursor at the start"
tabs:
  - label: "f,"
    text: |
      On the first comma. `;` goes on to the second. `,` back again.
  - label: "t)"
    text: |
      On the last letter before the bracket. Useful when you soon want to say "delete **up to** the bracket".
  - label: "F and T"
    text: |
      The same, to the left.
:::

:::quiz
questions:
  - q: "`connect(host, port, timeout)`, cursor on `c`. How do you get to the second comma?"
    options: ["l 17 times", "2f, or f, and then ;", "ww", "$"]
    answer: 2
    why: "A number in front repeats every motion."
  - q: "What does `d` have to do with `t)`?"
    options: ["dt) deletes up to the bracket: every motion is also a noun for commands", "Nothing", "It's a bug", "Only in visual mode"]
    answer: 1
    why: "That's why motions pay off twice. More on this in the next lesson."
:::

## In the file

:::cards
title: Larger distances
items:
  - {front: "`gg` and `G`", back: "To the beginning, to the end."}
  - {front: "`42G` or `:42`", back: "To line 42. An error message tells you the number."}
  - {front: "`{` and `}`", back: "To the previous or next empty line, so by paragraphs. In code it's often: function by function."}
  - {front: "`%`", back: "To the matching bracket. Is there one missing? This shows you."}
  - {front: "`Ctrl-d` and `Ctrl-u`", back: "Half a page down, up."}
  - {front: "`H`, `M`, `L`", back: "Top, middle, bottom **of the screen**."}
  - {front: "`*`", back: "To the next place where the word under the cursor occurs."}
  - {front: "`Ctrl-o`", back: "Back to where you were before the jump."}
:::

And the best for far-off destinations is searching: `/timeout` and Enter. If you can see where you want to go, type what's written there.

:::sort
prompt: "Which one do you take?"
buckets: [motion in the line, motion in the file, searching]
items:
  - {text: "To the opening bracket in this line", into: motion in the line, why: "`f(`"}
  - {text: "To the function `send_mail`, somewhere", into: searching, why: "`/send_mail`"}
  - {text: "To the end of the file, to add something", into: motion in the file, why: "`G`, then `o`"}
  - {text: "To line 218 from an error message", into: motion in the file, why: "`218G`"}
  - {text: "To the end of the current word", into: motion in the line, why: "`e`"}
:::

:::note
kind: tip
title: Relative line numbers
text: "`:set number relativenumber` shows the distance at the edge instead of the number. Then you **see**: the place is 7 lines further down, so `7j`. No more counting, no more pressing eight times."
:::

:::order
prompt: "Practise like this"
items:
  - "Day 1: `w`, `b`, `e`, `0`, `$`"
  - "Day 2: `f`, `t`, `;`"
  - "Day 3: `gg`, `G`, `{`, `}`, `%`"
  - "Day 4: `/`, `n`, `*`, `Ctrl-o`"
  - "Day 5: hide the arrow keys"
why: "Three new ones a day stick. Thirty at once don't."
:::

:::video
youtube_id: z4eA2eC28qg
title: "Give Me 20 Minutes and I'll Make You a Vim Motions Expert"
channel: DevOps Toolbox
minutes: 22
why: "All important motions one after another, on real code."
:::

:::think
prompt: |
  You observe yourself for ten minutes and see: `j` held down 14 times, `l` 40 times, mouse 6 times. What does each of these three tell you, and what will you try to replace it with first?
answer: |
  - **`l` 40 times:** you know where in the line you want to go, but you're walking there. That's `f`: look at the character at your destination, `f` and this character. If it isn't unique, `;`. Or `w` a few times. This one first, since it's the most frequent.
  - **`j` held down:** two cases. If you can **see** the destination: relative line numbers and `12j`. If you're **looking** for it: then you're scrolling in order to read, and `Ctrl-d` or `}` is better. If you know what it's called: `/`.
  - **Mouse 6 times:** mostly jumps right across the screen. `/` and two or three letters of what's there. Or switching windows, you'll learn that in a later lesson.

  Don't replace everything at once. One habit a week, the most frequent one. Stick a note on the screen with only this one key.

  And don't be a purist. `jjj` is perfectly fine. Thinking for half a second about which is the most elegant motion costs more than pressing three times. The aim isn't the fewest keys, it's **not having to think about moving**.
:::
