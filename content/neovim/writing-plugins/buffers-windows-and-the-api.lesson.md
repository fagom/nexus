---
title: A small window of your own
level: advanced
minutes: 11
summary: "Every plugin, even the largest, does three things: read text, change text, show something. With a dozen functions you can do that too. In this lesson you build a floating window with the tasks from your file, in 25 lines, and understand along the way what's happening in all the others."
outcomes:
  - Read and change text through the API
  - Create a scratch buffer and a floating window
  - Avoid the usual off-by-one errors
  - React to changes in a buffer
key_points:
  - Buffer, window and tab page are numbers. 0 means the current one.
  - Lines count from 0, the end isn't included.
  - Change by position, not by simulated keys.
  - A scratch buffer isn't listed, has no file, and disappears.
  - In callbacks from outside, first vim.schedule.
references:
  - {kind: docs, title: "Nvim API", url: "https://neovim.io/doc/user/api/", source: Neovim, minutes: 30, why: "The reference. Read the section on indexing at the beginning."}
  - {kind: docs, title: "Using Lua in Nvim", url: "https://neovim.io/doc/user/lua-guide/", source: Neovim, minutes: 20, why: "For the connections between API, functions and commands."}
  - {kind: docs, title: "Developing Lua plugins", url: "https://neovim.io/doc/user/lua-plugin/", source: Neovim, minutes: 15, why: "The official recommendations, also for your own windows."}
interview:
  - q: Why do plugins use the API instead of feedkeys or normal?
    level: advanced
    a: "Simulated keys depend on the state, on mappings, the mode, the cursor, and they change registers and the jump list. The API says exactly which buffer and which lines, works in buffers that nobody's looking at, and doesn't disturb the user. For a few things such as operators, normal with an exclamation mark is all right."
  - q: "What does vim.schedule do, and when do you need it?"
    level: advanced
    a: "It puts a function in the queue of the main loop. In callbacks from vim.uv, so timers, files, processes, most of the API isn't allowed, there's the error E5560. With vim.schedule, or vim.schedule_wrap around the callback, it runs a moment later where it's allowed."
---
All plugins, from the smallest to the giants, do the same three things: **read** text, **change** text, **show** something.

For that there's the API: functions that begin with `nvim_`. We're building something real with it: `:Todos` shows all lines with TODO from the current file in a floating window.

## Read

```lua
vim.api.nvim_buf_set_lines(0, 0, -1, false, {
  'def total(cart):',
  '    # TODO: round per invoice',
  '    return sum(cart)',
  '# TODO: write a test',
})
print(vim.api.nvim_buf_get_lines(0, 0, 2, false)[2])     -->     # TODO: round per invoice
print(vim.api.nvim_buf_line_count(0))                    --> 4
```

The first `0` = "the current buffer". Then `0, 2`: from line 0 up to **before** line 2.

:::slides
title: Counting like the API
frames:
  - title: "Lines from 0"
    text: "What you see as line 1 is 0 here."
    viz:
      - {type: array, title: buffer, values: [def, "# TODO", return, "# TODO"], tones: {0: active}}
  - title: "The end isn't included"
    text: "`get_lines(0, 0, 2)` = lines 0 and 1. Two pieces, since 2 − 0 = 2."
    viz:
      - {type: array, title: buffer, values: [def, "# TODO", return, "# TODO"], window: [0, 1], tones: {0: found, 1: found}}
  - title: "−1 is \"to the end\""
    text: "`(0, 0, -1)`: everything. `(0, -1, -1)`: the empty place **after** the last line, so for appending."
    viz:
      - {type: array, title: buffer, values: [def, "# TODO", return, "# TODO"], window: [0, 3], tones: {0: found, 1: found, 2: found, 3: found}}
:::

One exception that catches everybody: `nvim_win_get_cursor` returns the line from **1** and the column from 0.

## Change

:::compare
title: Two functions for everything
tabs:
  - label: Whole lines
    text: |
      `nvim_buf_set_lines(buf, from, to, false, new)`

      Replaces the lines from … to with `new`. The number may be different. `from == to` inserts, an empty `new` deletes. One function, three jobs.
  - label: Within the line
    text: |
      `nvim_buf_set_text(buf, line, col, line2, col2, new)`

      Only this piece. Marks and highlighting on the rest of the line stay put. The columns are **bytes** and not letters: `ä` has 2.
:::

:::quiz
questions:
  - q: "How do you insert a line right at the top without replacing anything?"
    options: ["set_lines(0, 0, 1, false, {'x'})", "set_lines(0, 0, 0, false, {'x'})", "set_lines(0, 1, 1, false, {'x'})", "set_lines(0, -1, -1, false, {'x'})"]
    answer: 2
    why: "From 0 to 0: replace nothing with one line. The first one would overwrite the first line, the last one append at the end."
  - q: "Why not simply `vim.cmd('normal! ggOx')`?"
    options: ["It's forbidden", "Too short", "It's the same", "It moves the cursor, only works in the current buffer, and depends on indentation settings"]
    answer: 4
    why: "The user would see their cursor jump. The API does it silently."
:::

## Show

```lua
local function todos()
  local lines = vim.api.nvim_buf_get_lines(0, 0, -1, false)
  local found = {}
  for number, line in ipairs(lines) do
    local text = line:match('TODO:%s*(.+)')
    if text then found[#found + 1] = ('%3d  %s'):format(number, text) end
  end
  if #found == 0 then return vim.notify('No TODOs') end

  local buf = vim.api.nvim_create_buf(false, true)          -- not listed, scratch
  vim.api.nvim_buf_set_lines(buf, 0, -1, false, found)
  vim.bo[buf].modifiable = false
  vim.bo[buf].bufhidden = 'wipe'                            -- disappears with the window

  local source = vim.api.nvim_get_current_win()
  local win = vim.api.nvim_open_win(buf, true, {
    relative = 'editor', width = 50, height = #found,
    row = 3, col = 10, border = 'rounded', style = 'minimal', title = ' TODOs ',
  })
  vim.keymap.set('n', 'q', '<cmd>close<cr>', { buffer = buf })
  vim.keymap.set('n', '<cr>', function()
    local target = tonumber(vim.api.nvim_get_current_line():match('%d+'))
    vim.api.nvim_win_close(win, true)
    vim.api.nvim_win_set_cursor(source, { target, 0 })
  end, { buffer = buf })
  return found
end

vim.api.nvim_create_user_command('Todos', function() todos() end, {})
print(todos())      --> { "  2  round per invoice", "  4  write a test" }
```

25 lines, and it can do something: a list, `Enter` jumps there, `q` closes.

:::cards
title: What's good about it
items:
  - {front: "Scratch buffer", back: "`nvim_create_buf(false, true)`: not in `:ls`, no question about saving."}
  - {front: "`bufhidden = 'wipe'`", back: "Leaves nothing behind. Forget it, and after a day there are 200 invisible buffers."}
  - {front: "Keys only here", back: "`buffer = buf`. `q` works normally everywhere else."}
  - {front: "`modifiable = false`", back: "The user can't destroy your list by mistake."}
:::

:::sort
prompt: "Which form suits?"
buckets: [Floating window, Quickfix list, vim.ui.select]
items:
  - {text: "Choose one of five things", into: vim.ui.select, why: "One line, and the user's favourite picker is used automatically."}
  - {text: "40 places in several files", into: Quickfix list, why: "`setqflist()`: walking through, `:cdo`, everything's there already."}
  - {text: "Show documentation briefly", into: Floating window, why: "`vim.lsp.util.open_floating_preview()` does the sizing for you."}
:::

Our TODO list would actually fit better in the **quickfix list**. The home-made window is for learning. Before you build one, always ask whether there isn't something that the user already knows.

## React

`nvim_buf_attach` calls you after each change, with the changed lines. Autocommands (`TextChanged`) are simpler and usually enough.

And one rule for everything that comes from outside (timers, processes, files):

```lua
vim.system({ 'echo', 'done' }, { text = true }, function(result)
  vim.schedule(function()                -- back onto the main track
    print(vim.trim(result.stdout))       --> done
  end)
end)
```

:::note
kind: warning
title: E5560
text: "`must not be called in a lua loop callback`: you're in a callback next to the main loop, there most `nvim_` functions are forbidden. `vim.schedule` (or `vim.schedule_wrap` round the function) solves it."
:::

:::order
prompt: "In a callback that comes later"
items:
  - "`vim.schedule`"
  - "Does the buffer still exist? `nvim_buf_is_valid(buf)`"
  - "Is it still the same text? (`vim.b[buf].changedtick`)"
  - "Only then change something"
why: "Between question and answer, the user's gone on typing, perhaps closed the file. This is the most frequent cause of errors in plugins."
:::

:::video
youtube_id: VGid4aN25iI
title: "Neovim Plugin From Scratch: Markdown Presentation (Part 1)"
channel: TJ DeVries
minutes: 20
why: "Builds a real plugin with floating windows live, including the mistakes."
:::

:::think
prompt: |
  You write a plugin that translates the selected text with a model. The answer takes 4 seconds. The user goes on writing in the meantime, including above the selection. What goes wrong if you've remembered "lines 10 to 14", and how do you solve it?
answer: |
  You overwrite the wrong thing. The user's inserted three lines above, now their text is at 13 to 17. You write the translation to 10 to 14: three foreign lines are destroyed and two of the old text remain. The worst thing: it happens **sometimes**, only with people who type quickly.

  Line numbers are addresses in a town that's being rebuilt. You need something that **moves along**: an extmark, one at the start and one at the end. (The next lesson.)

  1. When starting: set two extmarks around the area, remember buffer and marks.
  2. Show something ("translating …") as virtual text, so that the user knows it's working. Don't block them.
  3. When the answer comes: `vim.schedule`. Does the buffer still exist? Where are the marks **now**?
  4. Compare: does the text between the marks still say what I sent? If the user's changed something themselves, don't overwrite, but put the answer in a window next to it: "Your text has changed. Accept?"
  5. Replace with `nvim_buf_set_text`. A single change, so that **one** `u` brings back the original.

  Points 4 and 5 make the difference between a demo and something you trust. The rule behind it: what the user's typed belongs to the user. Everything that comes later has to ask.
:::
