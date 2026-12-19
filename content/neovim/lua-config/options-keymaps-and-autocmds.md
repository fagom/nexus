## An init.lua is a script that runs at start

Neovim looks for `init.lua` in its configuration directory and runs it before anything else. Everything in this lesson goes there.

## Options and the leader

`vim.opt.number = true` is `:set number`. `vim.g.mapleader = ' '` sets the key that `<leader>` stands for, and must come before the mappings that use it.

## Keymaps

`vim.keymap.set('n', '<leader>w', '<cmd>write<cr>', { desc = 'Save' })` maps in Normal mode. The right side can also be a function.

## Events

`vim.api.nvim_create_autocmd('BufWritePre', { group = g, callback = fn })` runs `fn` before every write. Always create the group first with `clear = true`.
