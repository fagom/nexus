## The configuration directory

`init.lua` is the entry point. Files in `lua/` are modules, `plugin/` files are sourced at startup, `ftplugin/` files per filetype, `after/` files run last, and `lua/` modules are loaded with `require('name')` or `require('dir.name')`.

## Loading defensively

`pcall(require, 'name')` returns `false` and the error instead of stopping. Report failures with `vim.notify`.

## Startup time

`nvim --startuptime file` writes a log of every file sourced and how long it took. In Lua, `vim.uv.hrtime()` gives nanoseconds for your own timings.
