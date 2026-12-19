## Why Lua

Neovim treats Lua as a first-class language. The editor embeds LuaJIT, so scripts are fast, and configuration, plugins and the built-in features of recent versions are written in it. Vimscript still works, but Lua is where new work happens.

## The vim table

Everything the editor exposes sits in one global table named `vim`. Options are `vim.o`, `vim.bo`, `vim.wo`, `vim.go` and `vim.opt`; variables are `vim.g`, `vim.b`, `vim.w` and `vim.v`; Vimscript functions are `vim.fn`; the stable API is `vim.api`; and Ex commands run through `vim.cmd`.

## Habits

Keep code in modules under `lua/`, load them with `require`, and wrap anything that may fail in `pcall`. Remember that values you read out of `vim.g` are copies.
