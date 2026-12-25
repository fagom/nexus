---
title: Teach it once, let it do it a hundred times
level: intermediate
minutes: 10
summary: "You show a new assistant how to fill in one form. Then you say: \"And now these 200.\" A macro is this showing. The skill isn't in recording, but in doing it so that it also fits the second form."
outcomes:
  - Record a macro and play it
  - Make it so that it works on every line
  - Correct a macro without recording it again
  - Choose between dot, macro, :normal and multiple cursors
key_points:
  - "qa starts, q stops, @a plays, @@ again."
  - Beginning at a fixed place, end where the next one starts.
  - Use motions that depend on the content, not on the column.
  - A macro stops by itself as soon as a movement fails.
  - It's just text in a register, so you can edit it.
references:
  - {kind: docs, title: "Repeating commands", url: "https://neovim.io/doc/user/repeat/", source: Neovim, minutes: 12, why: "Dot, macros, :normal and :global next to each other."}
  - {kind: docs, title: "Making big changes", url: "https://neovim.io/doc/user/usr_10/", source: Neovim, minutes: 15, why: "The section \"Record and playback\" with a complete example."}
  - {kind: docs, title: "Notable changes in 0.13", url: "https://neovim.io/doc/user/news-0.13/", source: Neovim, minutes: 15, why: "The section on multiple cursors, which are built in from this version on."}
interview:
  - q: What makes a good macro?
    level: intermediate
    a: "It starts by going to a defined position, such as 0, uses motions that depend on the content such as f comma or ciw instead of counting characters, and ends where the next run starts, usually with j. Then I can apply it with a count or to a selection. If a movement fails, it aborts, that's a feature, it doesn't destroy lines that don't fit."
  - q: "You need the same change on 40 lines. How do you choose between the dot, a macro and :normal?"
    level: intermediate
    a: "If it's one change, the dot, together with n or j. If the same keys fit every line of a range, normal, because I don't have to record anything. If there are several steps that depend on the content, a macro. And if it's only text for text, a substitution is better than all three, since it has a preview."
---
There's a new assistant in the office. You show them one form: "Name here, date there, stamp, next." And then: "Now the other 200, please."

A **macro** is exactly that. You do it once, Neovim watches, and does it again.

```text
tea            "tea",
rice     →     "rice",
salt           "salt",
```

:::slides
title: "Record for one line: qa I\" Esc A\", Esc j q"
frames:
  - title: "qa"
    text: "Recording into register `a`. At the bottom it says `recording @a`."
    viz:
      - {type: lines, values: [tea, rice, salt], pointers: {cursor: 0}, tones: {0: active}}
  - title: "I\", Esc"
    text: "Quotation mark at the beginning of the line. `I` goes there from anywhere."
    viz:
      - {type: lines, values: ['"tea', rice, salt], pointers: {cursor: 0}, tones: {0: active}}
  - title: "A\",, Esc"
    text: "At the end, quotation mark and comma."
    viz:
      - {type: lines, values: ['"tea",', rice, salt], pointers: {cursor: 0}, tones: {0: found}}
  - title: "j, q"
    text: "To the next line, **and only then** finish recording."
    viz:
      - {type: lines, values: ['"tea",', rice, salt], pointers: {cursor: 1}, tones: {0: found, 1: active}}
  - title: "2@a"
    text: "Twice more. Finished."
    viz:
      - {type: lines, values: ['"tea",', '"rice",', '"salt",'], tones: {0: found, 1: found, 2: found}}
:::

`@a` plays it, `@@` repeats the last, `20@a` twenty times.

## The second form is the test

A macro that works once is easy. One that works for all lines follows three rules:

:::cards
title: Three rules
items:
  - {front: "Fixed start", back: "Begin with `0`, `^`, `I` or a search. Never \"wherever I am right now\"."}
  - {front: "Say it by content, not by counting", back: "`f,` instead of `lllll`. `ciw` instead of `xxx`. The next word has a different length."}
  - {front: "End where the next one starts", back: "Usually `j`. Or `n`, if you jump from hit to hit."}
:::

:::quiz
questions:
  - q: "You type `100@a`, but there are only 12 lines. What happens?"
    options: ["Error, everything's undone", "After the last line j fails, and the macro stops", "Neovim hangs", "The last line's changed 88 times"]
    answer: 2
    why: "A failing movement ends the whole macro. So you can choose the number generously. (With `j` **at the end**, the last line is processed once and correctly.)"
  - q: "In the 7th line something's missing that your macro searches for with `f:`. What does `20@a` do?"
    options: ["Skips it", "Damages the line", "Stops there", "Asks"]
    answer: 3
    why: "Look at it, treat this one by hand, carry on with `@@`. If you'd rather skip: `:'<,'>normal @a`, there each line's a run of its own."
:::

## Correct it, instead of recording again

A macro's just **text in a register**. The one from above is `I"^[A",^[j` (`^[` is Esc).

:::order
prompt: "Repair a macro"
items:
  - "`\"ap`: paste it on an empty line"
  - "Change it like any other text"
  - "`0\"ay$`: back into the register"
  - "`dd`: away with the line"
  - "`@a`: try it out"
why: "Or append something: `qA` (capital) records **on to** the end."
:::

## Which tool for which repetition?

:::compare
title: Four ways of saying "again"
tabs:
  - label: Dot
    text: |
      **One** change, places by hand or with `n`. Always first.
  - label: Macro
    text: |
      **Several** steps that belong together. Needs a moment's thought about start and end.
  - label: ":normal"
    text: |
      The same keys on each line of a range, without recording:

      `:'<,'>normal A;`

      A semicolon at the end of all the selected lines. For many macros, that's the simpler solution.
  - label: Multiple cursors
    text: |
      Built in from **0.13**: `Q` sets another cursor, then you type in all places at once and **see** it. `Ctrl-l` clears them away. Before that with a plugin.
:::

:::sort
prompt: "What do you take?"
buckets: [dot, ":normal", macro]
items:
  - {text: "A comma at the end of 40 consecutive lines", into: ":normal", why: "`:'<,'>normal A,`"}
  - {text: "Rename a variable in 3 places", into: dot, why: "`ciw…`, `n`, `.`"}
  - {text: "`name: tea, price: 20` → `tea = 20`, in 60 lines", into: macro, why: "Several steps. (Or `:s` with groups.)"}
  - {text: "Put `# ` in front of each line of a paragraph", into: ":normal", why: "Or simply `gcip`: commenting is built in since 0.10."}
:::

## A whole list at once

You've got a macro in `a` and want to use it on all lines containing `TODO`:

`:g/TODO/normal @a`

Or in all files of a search: `:cdo normal @a`. That's how small tools become large ones. (`:g` and `:cdo` have their own lessons.)

:::note
kind: tip
title: First on one, then on ten
text: "Try it on the second line and look closely. Then `5@a`. Then the rest. If it goes wrong, `u` undoes the whole playback, or you go back with `:earlier 1f` to the last saved state."
:::

:::video
youtube_id: wRFEBw02aT8
title: "vim Macros: Why and How-To!"
channel: Luke Smith
minutes: 7
why: "Several real examples, from the simple to the slightly crazy."
:::

:::think
prompt: |
  You have 80 lines in the form `Rao, Asha <asha@example.com>` and need `asha@example.com;Asha;Rao`. A macro, `:s`, a small script, or ask a coding agent? Consider all four for two situations: (a) this once, now. (b) every Monday, by a colleague.
answer: |
  **(a) Once:**

  - `:s` is the quickest here for anybody who knows groups: `:%s/\v(\w+), (\w+) \<(.+)\>/\3;\2;\1/`. One line, with a preview. If the names have hyphens or two parts ("de Souza, Maria"), `\w+` doesn't fit, and you see it in the preview **immediately**. (`[^,]+` instead.)
  - A macro: `0dt,` cut the surname, … it works, needs three registers and some thought. Better if the lines are too irregular for a pattern.
  - An agent: "Convert these 80 lines." Takes ten seconds. But check it: 80 lines, are there still 80? Nothing invented? A model usually gets it right and occasionally "corrects" a name. For addresses I'd rather have it write the **pattern** and run it myself.
  - A script: too much for once.

  **(b) Every Monday, by a colleague:** a script, no question. In the repository, with a test for "de Souza". A macro lives in your register, on your computer, in your head.

  That's the actual boundary: macros and `:s` are for things that you see **and throw away**. As soon as somebody asks "can you do that again next week?", it's no longer editing but a program. Then write it as one. (The agent helps with that gladly.)
:::
