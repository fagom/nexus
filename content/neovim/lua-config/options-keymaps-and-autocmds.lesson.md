---
title: Furnishing your workshop
level: intermediate
minutes: 11
summary: "A carpenter doesn't buy a furnished workshop. The hammer hangs where the hand reaches. Neovim gives you three things for this: switches (options), handles (keymaps) and \"whenever X, then Y\" (autocommands). 40 lines are enough for a good beginning, and you'll understand every one of them."
outcomes:
  - Write an init.lua that you understand
  - Set your own keys without covering important ones
  - React to events with autocommands
  - Create your own commands
key_points:
  - Set the leader before all the other keys.
  - "vim.keymap.set(mode, keys, what, opts), and always with desc."
  - "Autocommands in a group with clear = true, otherwise they pile up."
  - First look at what's already built in.
  - A setting you can't explain gets thrown out.
references:
  - {kind: docs, title: "Using Lua in Nvim", url: "https://neovim.io/doc/user/lua-guide/", source: Neovim, minutes: 20, why: "Options, mappings, autocommands and commands, one section each."}
  - {kind: code, title: "kickstart.nvim", url: "https://github.com/nvim-lua/kickstart.nvim", source: nvim-lua, minutes: 30, why: "One commented file as a starting point. Meant for reading and not only for copying."}
  - {kind: docs, title: "Autocommands", url: "https://neovim.io/doc/user/autocmd/", source: Neovim, minutes: 20, why: "The list of all events, for looking up."}
interview:
  - q: Why do autocommands belong in an augroup with clear = true?
    level: intermediate
    a: "Because every sourcing of the configuration would otherwise add them again. After five times, formatting on save runs five times. With clear, the group's emptied first. In addition I can remove or replace everything together by its name."
  - q: How do you find out who set a mapping?
    level: intermediate
    a: "With :verbose nmap and the keys. It shows the right-hand side, the description and the file with the line in which it was last set. The same works for options, :verbose set tabstop. For most \"why doesn't my key work\" questions that's the answer."
---
You could take over a finished configuration. It'll have 2,000 lines, look great, and on the first problem you'll be standing in somebody else's workshop.

Or you hang up one tool after another. It takes longer, and it's yours.

Everything's in one file: `:e $MYVIMRC` opens it (usually `~/.config/nvim/init.lua`).

## Switches: options

```lua
vim.g.mapleader = ' '            -- the space bar as "my" key. Right at the top!

vim.o.number = true              -- line numbers …
vim.o.relativenumber = true      -- … as distances
vim.o.ignorecase = true          -- search ignores case …
vim.o.smartcase = true           -- … unless you type a capital
vim.o.expandtab = true           -- spaces instead of tabs
vim.o.shiftwidth = 4
vim.o.undofile = true            -- undo survives quitting
vim.o.scrolloff = 8              -- always keep 8 lines around the cursor
vim.o.signcolumn = 'yes'         -- so that the text doesn't jump
vim.o.splitright = true
```

Don't know what one does? `:h 'scrolloff'`, with the quotation marks. Everything's in there.

## Handles: keymaps

```lua
local map = vim.keymap.set
map('n', '<leader>w', '<cmd>write<cr>', { desc = 'Save' })
map('n', '<C-h>', '<C-w>h', { desc = 'Window to the left' })
map('n', '<leader>o', '<cmd>copen<cr>', { desc = 'Open the list' })
map('x', '<leader>p', '"_dP', { desc = 'Paste, without losing the copy' })
map('n', '<leader>n', function()
  vim.o.relativenumber = not vim.o.relativenumber
end, { desc = 'Switch relative numbers' })
```

:::slides
title: One line, four parts
nodes:
  m: lock 0,1.4 Mode | n, i, x, t
  l: panel 4.6,1.4 Keys | <leader>w
  r: tool 9.2,1.4 What? | keys or function
  d: note 13.8,1.4 desc | in words
frames:
  - title: "Mode"
    text: "`n` normal, `i` insert, `x` visual, `t` terminal. Several: `{ 'n', 'x' }`."
    links: ["m -> l", "l -> r", "r -> d"]
    hot: [m]
  - title: "Keys"
    text: "`<leader>` is your own area: nothing's there from the start, so you cover nothing."
    links: ["m -> l", "l -> r", "r -> d"]
    hot: [l]
  - title: "What?"
    text: "Keys that are typed for you, or a Lua function."
    links: ["m -> l", "l -> r", "r -> d"]
    hot: [r]
  - title: "desc"
    text: "Always write it. It shows up in the help, in pickers, and in half a year you'll be glad."
    links: ["m -> l", "l -> r", "r -> d"]
    hot: [d]
:::

:::quiz
questions:
  - q: "`vim.g.mapleader = ' '` is at the end of the file. The leader mappings don't react to the space bar. Why?"
    options: ["The space bar isn't allowed", "Leader's read at the moment the mapping's created. At that time it was still the backslash", "desc is missing", "Restart the computer"]
    answer: 2
    why: "Hence right at the top, before plugins too."
  - q: "You put something on `s`. What do you lose?"
    options: ["The built-in s (replace a character). Not bad, since cl does the same, but you should decide that knowingly", "Nothing", "Saving", "Searching"]
    answer: 1
    why: "Before each mapping: `:h s`. What's there already, and do I need it?"
:::

Since 0.11 there's a lot already: `grn` rename, `gra` actions, `grr` references, `]d` next problem, `]q` next hit, `gcc` comment. Before you set something up, look whether it exists.

## Whenever X, then Y: autocommands

```lua
local group = vim.api.nvim_create_augroup('my_config', { clear = true })

vim.api.nvim_create_autocmd('BufWritePre', {
  group = group,
  desc = 'Remove spaces at the end of lines',
  callback = function()
    local view = vim.fn.winsaveview()
    vim.cmd([[keeppatterns %s/\s\+$//e]])
    vim.fn.winrestview(view)
  end,
})

vim.api.nvim_create_autocmd('FileType', {
  group = group,
  pattern = { 'markdown', 'gitcommit' },
  callback = function()
    vim.opt_local.wrap = true
    vim.opt_local.spell = true
  end,
})
```

:::cards
title: Events you'll need
items:
  - {front: "`BufWritePre`, `BufWritePost`", back: "Before and after saving. For formatting, for tests."}
  - {front: "`FileType`", back: "A file of a certain type is opened. For settings per language."}
  - {front: "`BufReadPost`", back: "After reading in. For example: back to the last position."}
  - {front: "`TextYankPost`", back: "After copying. Many people let the text light up briefly: `vim.hl.on_yank()`, from 0.13 `vim.hl.hl_op()`."}
  - {front: "`LspAttach`", back: "A language server is connected. The right place for its keys."}
:::

**The group with `clear = true` is important.** Without it, every time you source the configuration, another copy is added, and after five times the text is formatted five times.

## Commands of your own

```lua
vim.api.nvim_create_user_command('Count', function(opts)
  local lines = vim.api.nvim_buf_get_lines(0, opts.line1 - 1, opts.line2, false)
  vim.notify(#lines .. ' lines')
end, { range = '%', desc = 'Count lines' })
```

Now there's `:Count`, and `:'<,'>Count` for the selection. The names have to begin with a capital letter.

:::sort
prompt: "What do you take?"
buckets: [Option, Keymap, Autocommand, Command]
items:
  - {text: "Four spaces per indentation, everywhere", into: Option, why: "`shiftwidth`."}
  - {text: "Something you do 50 times a day", into: Keymap, why: "Short and always the same."}
  - {text: "In Markdown files, spelling should be on", into: Autocommand, why: "Or a file `ftplugin/markdown.lua`, that's even simpler."}
  - {text: "Something you do once a week, with a name", into: Command, why: "You'll have forgotten a key by then. `Tab` completes the name."}
:::

:::note
kind: warning
title: One key for every wish
text: "Every new mapping is something that you have to remember, and that doesn't exist on the server. Rule of thumb: only once you've done something laboriously for the third time. And once a month throw out what you haven't used."
:::

:::order
prompt: "\"My key isn't working!\""
items:
  - "`:verbose nmap <leader>w`: is it there? Who set it last?"
  - "Right mode?"
  - "Does the terminal even let the key through? (`Ctrl-v` and the key, in insert mode)"
  - "`nvim --clean`: does the problem exist without the configuration?"
why: "In 8 out of 10 cases the first line says it: a plugin set it later."
:::

:::video
youtube_id: m8C0Cq9Uv9o
title: "The Only Video You Need to Get Started with Neovim"
channel: TJ DeVries
minutes: 34
why: "Goes through a well-commented starting configuration line by line."
:::

:::think
prompt: |
  You take over kickstart, LazyVim or a colleague's configuration, and it's great. After three months something's broken after an update. What's the actual price of a finished configuration, and what's a sensible middle way?
answer: |
  The price isn't that it breaks, your own does too. The price is that you **don't know where to look**. With 2,000 lines by someone else, "why does Enter do something strange in insert mode?" is an archaeological question.

  The other extreme costs as well: whoever starts from zero spends weeks on things others have long since solved, and gives up perhaps before it's any good.

  In between, there are three honest ways:

  1. **A small starting file such as kickstart**, *copied into your repository*. From now on it's yours. Read it from top to bottom, once, with `:h` next to it. An evening. Delete what you don't understand and miss nothing.
  2. **A distribution such as LazyVim**, if you want an IDE and no hobby. Then accept its keys and its updates, and write down only your deviations. That's a completely respectable choice.
  3. **From zero with what's built in**, since 0.12 that gets you astonishingly far: plugin manager, LSP, completion, commenting. 100 lines.

  What doesn't work: a bit of everything. Copied pieces from five configurations, each with its own idea of `<leader>f`.

  A test for "is it mine?": point at any line. Can you say what would be missing without it? If not: comment it out, and see whether you notice within a week.
:::
