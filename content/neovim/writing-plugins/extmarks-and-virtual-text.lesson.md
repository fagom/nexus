---
title: Sticky notes that move along
level: advanced
minutes: 10
summary: "You stick a note on page 40 of a manuscript. Somebody inserts ten pages before it. The note's now on page 50, and still in the right place. Extmarks are such notes. The error messages next to your code, the colours of Git, the search hits: all of them are extmarks."
outcomes:
  - Set a mark that moves with the text
  - Show virtual text, signs and highlighting
  - Use namespaces and clear up properly
  - Draw without slowing down the editor
key_points:
  - A line number gets out of date. An extmark doesn't.
  - Virtual text isn't in the file.
  - "One namespace per purpose, clear it before drawing."
  - Take existing colours, don't mix your own.
  - Draw only what's visible.
references:
  - {kind: docs, title: "nvim_buf_set_extmark", url: "https://neovim.io/doc/user/api/", source: Neovim, minutes: 15, why: "All options. The list is long, you'll need six of them."}
  - {kind: docs, title: "Diagnostics", url: "https://neovim.io/doc/user/diagnostic/", source: Neovim, minutes: 12, why: "The largest user of extmarks in the editor itself. If you've got messages, use this instead of your own."}
  - {kind: code, title: "gitsigns.nvim", url: "https://github.com/lewis6991/gitsigns.nvim", source: Lewis Russell, minutes: 15, why: "Well readable code for signs at the edge."}
interview:
  - q: What are extmarks, and why aren't line numbers enough?
    level: advanced
    a: "Extmarks are positions in the buffer that Neovim keeps up to date on every change. If I insert ten lines above, a remembered line number's wrong, the extmark isn't. In addition they can carry decoration: highlighting, signs, virtual text. Diagnostics, inlay hints and Git signs are built on them."
  - q: How do you avoid duplicate decorations?
    level: advanced
    a: "Own namespace, and before each redrawing nvim_buf_clear_namespace over the area. Or give the extmark a fixed id, then a further call moves the existing one instead of creating a second."
---
Page 40 of the manuscript has a note: "Check this!" Somebody inserts ten pages before it. If you'd written "page 40" on a list, you'd be looking in the wrong place now. The **note** moved along.

```lua
local ns = vim.api.nvim_create_namespace('demo')
vim.api.nvim_buf_set_lines(0, 0, -1, false, { 'tea = 20', 'rice = 60', 'salt = 15' })

local id = vim.api.nvim_buf_set_extmark(0, ns, 1, 0, {})          -- on "rice", line 1
vim.api.nvim_buf_set_lines(0, 0, 0, false, { '# prices', '' })    -- two lines above it
print(vim.api.nvim_buf_get_extmark_by_id(0, ns, id, {})[1])       --> 3
```

You set it on line 1. Now it says 3, without your having done anything. That's an **extmark**.

## A note can show something

:::slides
title: What an extmark can carry
frames:
  - title: "Only a position"
    text: "Invisible. For remembering."
    viz:
      - {type: lines, values: ["tea = 20", "rice = 60", "salt = 15"], tones: {1: active}}
  - title: "Highlighting: end_col and hl_group"
    text: "Colours a piece of text."
    viz:
      - {type: lines, values: ["tea = 20", "rice = [60]", "salt = 15"], tones: {1: amber}}
  - title: "Virtual text: virt_text"
    text: "Stands there, but isn't in the file. You can't select or save it."
    viz:
      - {type: lines, values: ["tea = 20", "rice = 60      ← 20% more than in May", "salt = 15"], tones: {1: blue}}
  - title: "Sign: sign_text"
    text: "At the edge, next to the line number."
    viz:
      - {type: lines, values: ["   tea = 20", "▎ rice = 60", "   salt = 15"], tones: {1: found}}
:::

```lua
vim.api.nvim_buf_set_extmark(0, ns, 3, 7, {
  end_col = 9, hl_group = 'WarningMsg',                    -- colour "60"
  virt_text = { { ' ← 20% more than in May', 'Comment' } },
  sign_text = '▎', sign_hl_group = 'WarningMsg',
})
local m = vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, { details = true })
print(#m, m[2][4].virt_text[1][1])      --> 2  ← 20% more than in May
print(vim.api.nvim_buf_get_lines(0, 3, 4, false)[1])       --> rice = 60
```

The last line shows it: in the file there's still only `rice = 60`.

:::cards
title: You see these every day
items:
  - {front: "Error messages next to the line", back: "Virtual text from `vim.diagnostic`."}
  - {front: "Types shown in grey between the code", back: "Inlay hints: virtual text **in** the line (`virt_text_pos = 'inline'`)."}
  - {front: "Green and red lines at the edge", back: "Signs from gitsigns."}
  - {front: "AI suggestions in grey", back: "`virt_text` for the first line, `virt_lines` for the following ones."}
:::

:::quiz
questions:
  - q: "The user copies a line that has virtual text next to it, and pastes it. Does the virtual text come along?"
    options: ["Yes", "Only with yy", "No, it isn't text in the buffer", "Only the colour"]
    answer: 3
    why: "Nor is it found by a search, saved, or seen by the language server."
  - q: "Your function runs after every save. After an hour there are 60 messages next to each line. What's missing?"
    options: ["nvim_buf_clear_namespace before drawing", "A larger screen", "A pause", "Another colour"]
    answer: 1
    why: "Everybody forgets this once."
:::

## Clearing up: namespaces

A **namespace** is your own pad of notes. If you clear it, only yours disappear, not those of the others.

```lua
local function draw(buf)
  vim.api.nvim_buf_clear_namespace(buf, ns, 0, -1)           -- first all of mine away
  for row, line in ipairs(vim.api.nvim_buf_get_lines(buf, 0, -1, false)) do
    if #line > 80 then
      vim.api.nvim_buf_set_extmark(buf, ns, row - 1, 80, { end_col = #line, hl_group = 'ErrorMsg' })
    end
  end
end
vim.api.nvim_buf_set_lines(0, 0, -1, false, { 'short', ('x'):rep(100) })
draw(0); draw(0); draw(0)
print(#vim.api.nvim_buf_get_extmarks(0, ns, 0, -1, {}))      --> 1
```

Called three times, still only one mark. If your drawing function survives that, it's right.

:::compare
title: Colours
tabs:
  - label: Link instead of mixing
    text: |
      `vim.api.nvim_set_hl(0, 'MyPluginPrice', { link = 'WarningMsg', default = true })`

      It fits in with every colour scheme, light and dark, and with `default` the user can change it.
  - label: Not like this
    text: |
      `{ fg = '#ff0000' }`: unreadable for somebody.
  - label: Which exist?
    text: |
      `:hi` shows all. Usual: `Comment`, `WarningMsg`, `ErrorMsg`, `Added`, `Changed`, `Removed`, `DiagnosticHint`. `:Inspect` says what's under the cursor.
:::

:::sort
prompt: "Your own extmark, or is there something ready-made?"
buckets: [Your own extmark, vim.diagnostic, Quickfix]
items:
  - {text: "\"Line 12 has a problem\"", into: vim.diagnostic, why: "Then `]d`, the float and the counter in the status line work by themselves."}
  - {text: "Show the test duration behind every test", into: Your own extmark, why: "Virtual text."}
  - {text: "Places in ten files", into: Quickfix, why: "Extmarks only live in open buffers."}
  - {text: "Remember a position for later", into: Your own extmark, why: "Without decoration."}
:::

## Quickly, even with 50,000 lines

:::order
prompt: "When it stutters, in this order"
items:
  - "Don't draw at every key press but after a short pause (debounce)"
  - "Only the changed lines instead of the whole file"
  - "Only the **visible** lines: `vim.fn.line('w0')` to `line('w$')`"
  - "A *decoration provider*: Neovim asks you for each line while drawing"
why: "Most need only the first. The last is what tree-sitter highlighting does, with `ephemeral = true`: the mark only exists for this one frame."
:::

:::note
kind: insight
title: Less is more
text: "It's tempting to show everything: type, author, test duration, complexity, a hint from the AI. At some point there's more next to the code than code. Ask with each: does the user need it **always**, or only on request? For the second there are keys."
:::

:::video
youtube_id: hUyiJzDiHik
title: "Have You Tried Marks in Neovim?"
channel: Wes Higbee
minutes: 10
why: "Marks and what can be built with them, from the user's side."
:::

:::think
prompt: |
  You want to show next to each function how often it's called in production (from your monitoring): `total()  ⟵ 12,400/h`. How do you find the lines, where do the numbers come from, when do you draw again, and what do you do if the monitoring doesn't answer?
answer: |
  **Lines:** tree-sitter, a query for function definitions. Not a regular expression, otherwise you'll also match comments. The extmark goes to the end of the line with the name.

  **Numbers:** a request for the entire file, not one per function. `vim.system({'curl', …}, callback)` or `vim.net.request`, never blocking. Keep the answer in memory, per file, for perhaps five minutes. Production doesn't change every second, and opening a file must not cost anything.

  **Drawing:** when opening, and when the numbers arrive. **Not** on every change: extmarks move along by themselves, that's exactly the point. If a function's renamed, the number's out of date until saving, fine. So: `BufReadPost` and `BufWritePost`, before it clear the namespace.

  **No answer:** show **nothing**. Not "0/h" (that'd be a lie, somebody deletes the function because of it!), not an error message on every opening. A single quiet note in `:checkhealth` or in the log. If the numbers are old, say so: `⟵ 12,400/h (yesterday)`.

  Beyond the technology, two questions:

  - Is the number visible to everybody who opens the file? Then also in screen sharing with customers.
  - Always on, or a key? I'd say: a command `:Traffic` that switches it on and off. When cleaning up it's worth gold, when writing it's a distraction.

  And a warning next to small numbers: a function that runs once a year (the annual accounts!) shows 0/h. "Not called" and "not needed" are two different things.
:::
