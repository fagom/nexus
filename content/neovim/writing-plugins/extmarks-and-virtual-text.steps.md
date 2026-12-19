## 1
### Positions that move

A line number is a poor way to remember a place in text. The moment a line is inserted above it, the number is wrong. Editors solve this with *marks* that the editor itself keeps correct as text changes. You met the user-facing ones, `ma` and `'a`, in an earlier lesson. Neovim's programmable version is the **extmark** ("extended mark"), and it is the foundation of almost everything a plugin draws: diagnostics, git signs, inlay hints, search highlights in pickers, indent guides, a "current word" highlight, and the virtual text that many plugins add.

```lua
local ns = vim.api.nvim_create_namespace('my-plugin')
local id = vim.api.nvim_buf_set_extmark(0, ns, row, col, opts)
```

An extmark has a **namespace**, a **position** (zero-based row and column, like the rest of the API), an **id**, and optional **decoration** set through `opts`. The first lab cell creates a highlight on columns 11 to 15 of row 0 (`end_col` is exclusive) and reads it back with `nvim_buf_get_extmark_by_id(0, ns, id, { details = true })`, which prints the row and column and a table of details: `hl_group`, `end_row`, `end_col`, `priority`, the gravity settings. Then it inserts a line above, and asks for the marks again: the extmark is now on row **1**, and its column is unchanged. The editor moved it.

#### What happens when the text changes

Mark positions follow the text. Insert lines above and the mark moves down; delete the text it sits in and the mark moves to where the deletion happened (or is removed, depending on options); insert at its exact position and **gravity** decides which side the mark ends up on (`right_gravity`, default true, means it moves right with the inserted text). A range mark has a start and an end, each with its own gravity (`end_right_gravity`). These rules are why decorations stay attached to the right words while you type, without the plugin recomputing anything.

#### Namespaces

A **namespace** is a number you get by name with `nvim_create_namespace('name')`. It is how plugins stay apart. Your marks and a diagnostic plugin's marks can be on the same line without interfering, `nvim_buf_get_extmarks(buf, ns, ...)` lists only yours, and `nvim_buf_clear_namespace(buf, ns, 0, -1)` removes only yours. The lab demonstrates it: after clearing the `hints` namespace, the `demo` namespace still has its mark (`[0, 1]`). Always create the namespace once at the top of your module, with a name that includes your plugin's name, and never clear one that is not yours.

#### Reading marks back

```lua
vim.api.nvim_buf_get_extmarks(buf, ns, start, end_, opts)
```

`start` and `end_` can be `0` and `-1` for the whole buffer, or `{ row, col }` positions. The result is a list of `{ id, row, col, details }`; pass `{ details = true }` to include the options. This is also how you write a test for decoration: draw, read back, compare. The checks in this lesson do precisely that.

## 2
### Highlights, signs and virtual text

The options table decides what a mark draws. These are the ones you need.

#### Highlight a range

```lua
vim.api.nvim_buf_set_extmark(0, ns, row, col, { end_row = row, end_col = col2, hl_group = 'Search' })
```

With an end position and `hl_group`, the text between the two positions is highlighted. The first task puts this in a loop: for each line, find each plain occurrence of the needle with `line:find(needle, start, true)` (the `true` means "plain text, not a pattern"), convert the one-based `s, e` to a zero-based start `s - 1` and an exclusive end `e`, set the mark, and continue from `e + 1`. The check runs it on `one two one`, `three one` and `none`, expects four marks at exact columns, runs it again expecting still four (the namespace is cleared first), and a needle that does not occur gives zero.

Highlight **groups** are the link between marks and colours. They are defined by the colour scheme (`Search`, `Comment`, `WarningMsg`, `DiagnosticError` ...) and you can define your own with `vim.api.nvim_set_hl(0, 'MyAccent', { fg = '#ff8800', bold = true })`, or link one to another with `{ link = 'Comment' }`, which the last lab cell shows and reads back with `nvim_get_hl`. Prefer **links to standard groups** over hard-coded colours, so your plugin looks right in every colour scheme, and re-apply custom groups in a `ColorScheme` autocommand, because switching schemes clears them. `{ default = true }` defines a group only if the user has not.

#### Signs

`sign_text = '>>'` (one or two cells) puts a sign in the sign column on the mark's line, and `sign_hl_group` colours it. The sign column must be visible (`vim.opt.signcolumn = 'yes'` or `'auto'`). This is what the git signs of the previous module are. Because signs are extmarks, they move with their line and need no separate sign API.

#### Virtual text and virtual lines

```lua
{ virt_text = { { ' <- 24 chars', 'WarningMsg' } }, virt_text_pos = 'eol' }
{ virt_lines = { { { 'a virtual line', 'Comment' } } } }
```

**Virtual text** is drawn by the editor but is not in the buffer. `virt_text` is a list of `{ text, highlight }` chunks, and `virt_text_pos` chooses where: `'eol'` after the line, `'overlay'` over the existing text, `'right_align'` at the window's right edge, and `'inline'` in the middle of the line at the mark's column (available in recent versions; inlay hints use it). **Virtual lines** (`virt_lines`) add whole extra lines above or below, with `virt_lines_above = true` to put them above. Diagnostics, inlay hints, git blame lines and "N references" lenses are all done this way.

Because it is not text, virtual text cannot be selected or yanked, does not appear in the file, and does not shift positions in the text. The lab prints the buffer after adding it, and the lines are unchanged. That is the point: you can decorate a file with information without modifying it.

The second task makes a small linter-like decoration: for every line longer than a limit, add virtual text at the end of the line with the length. The check requires the exact chunk (`' 24 chars'` with `WarningMsg`), the position `eol`, only the long lines, idempotence (run twice, same marks), and zero marks when no line is long enough.

#### Other options worth knowing

`priority` decides which highlight wins when marks overlap (higher wins). `line_hl_group` and `number_hl_group` colour the whole line or the line number. `conceal` replaces text with a character (used to render Markdown links or hide syntax). `ephemeral = true` marks are for decoration providers (below). `id = n` updates an existing mark instead of creating a new one, which is an efficient way to move a mark. `nvim_buf_del_extmark(buf, ns, id)` removes one.

## 3
### Namespaces, clearing and cost

Decoration is *derived data*. It is computed from the text (the long lines, the TODOs, the matches) and it is wrong the moment the text changes in a way the editor cannot track by itself, such as a line that was edited so that it is now longer. So every decoration plugin has the same loop: **trigger, clear, compute, draw**.

```lua
local function redraw()
  vim.api.nvim_buf_clear_namespace(buf, ns, 0, -1)   -- 1. remove what you drew before
  for row, line in ipairs(lines) do                  -- 2. compute from the current text
    if condition(line) then vim.api.nvim_buf_set_extmark(buf, ns, row - 1, 0, { ... }) end   -- 3. draw
  end
end
```

The trigger is an autocommand (`TextChanged`, `BufEnter`, `LspAttach`), an `on_lines` callback, or a keypress. Clearing first is what makes the function **idempotent**: running it twice gives the same result as once. Every lab task in this lesson checks idempotence, because forgetting the clear is the commonest bug, and it shows up as "my highlights get darker" or "I see each hint twice".

#### Keeping it cheap

Redrawing on every keystroke across a big file is wasteful. Several techniques help. **Draw only what is needed**: limit work to the visible lines (`vim.fn.line('w0')` and `line('w$')`) or to the changed range reported by `on_lines`. **Debounce** the trigger so that a burst of keystrokes causes one redraw (the next lesson builds a debounce). **Batch** the work in one function so that the screen updates once. For decoration that must follow the viewport smoothly (rainbow brackets, a context line), Neovim offers **decoration providers** (`nvim_set_decoration_provider`), whose callbacks run when a window is redrawn and set *ephemeral* extmarks for the visible lines only, which last a single redraw. That is how the editor's own tree-sitter highlighter works, and it is the right tool when the visible region is small and the buffer is huge.

#### The jump list in a float

The harder task builds a tiny picker from the pieces of this module. It collects the lines containing `TODO`, shows them as `<line number>: <text>` in a floating scratch buffer that is entered, and maps `<CR>` there. The mapping reads the current line, parses the number from the front, closes the float, moves the cursor of the **original** window and makes it current again:

```lua
vim.keymap.set('n', '<CR>', function()
  local n = tonumber(vim.api.nvim_get_current_line():match('^(%d+):'))
  vim.api.nvim_win_close(win, true)
  if n then
    vim.api.nvim_win_set_cursor(origin, { n, 0 })
    vim.api.nvim_set_current_win(origin)
  end
end, { buffer = buf })
```

The check opens the float, places the cursor on its second item, presses Enter with real keys, and then verifies that the float no longer exists, the current window is the original one, and the cursor is on line 5. The design points are the ones that matter in every picker: remember the origin window before opening anything, make the mapping **buffer-local** so it does not leak, encode what you need to find the item again in the line itself (or in a table keyed by row), and close before you jump.

#### Putting it together

An extmark gives you: a place that moves, a namespace to own, and a way to draw without changing text. With the buffer and window functions of the previous lesson you can already build most of what you see in modern Neovim: an inline hint, a gutter marker, a highlighted match, a floating list. The next lesson turns that code into a proper plugin: a module with defaults, commands, completion, validation, help and a health check.
