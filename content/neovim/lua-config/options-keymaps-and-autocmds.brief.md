### What this is about
The three building blocks of a configuration: options, keymaps and autocommands, plus your own commands. You write real `init.lua` files that the labs load into a headless Neovim and then test by typing keys.

### What you need to know
- Set `vim.g.mapleader` before any mapping that uses `<leader>`. `vim.opt.number = true` is `:set number`.
- `vim.keymap.set(mode, lhs, rhs, { desc = ... })` takes a string or a Lua function as `rhs` and is non-recursive by default. In a function mapping `vim.v.count1` is the typed count.
- `vim.api.nvim_create_autocmd(event, { group, pattern, callback })` runs on an event. Create the group with `nvim_create_augroup(name, { clear = true })` so that re-sourcing does not duplicate it.
- `vim.api.nvim_create_user_command('Name', fn, { nargs = 1 })` defines `:Name`; the callback gets a table with `args`.

### What you'll do
Run the cells to load a configuration and trigger its mappings, command and autocommand. Then do the tasks: the first settings, trimming whitespace on save, and a counted mapping.

## Task 1
Write `init_lua()` returning an `init.lua` that sets the leader to a space, turns on `number`, `relativenumber`, `ignorecase` and `smartcase`, and maps `<leader>w` in Normal mode to write the file, with a `desc`.

## Task 2
Write `init_lua()` so that trailing whitespace is removed from every line before each write. Use an augroup named `trim` created with `clear = true`, so that sourcing the file twice leaves one autocommand. The cursor must not move.

## Task 3
Write `init_lua()` that sets the leader to a space and maps `<leader>d` in Normal mode to a **Lua function** that duplicates the current line below itself `count` times (once when no count is given). `3<leader>d` makes three copies and the cursor stays on the original line.
