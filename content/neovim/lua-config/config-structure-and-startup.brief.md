### What this is about
How a configuration is organised and how it starts: `init.lua`, `lua/` modules, `plugin/`, `ftplugin/` and `after/`, in what order they run, how `require` caches, how to load safely with `pcall`, and how to measure startup time. The labs use real config directories.

### What you need to know
- Order: `init.lua`, then `plugin/` files, then `start` packages, then `after/`. `ftplugin/<type>.lua` runs when a buffer gets that filetype.
- `require('a.b')` loads `lua/a/b.lua` once and caches the result in `package.loaded`. Namespace your modules so they do not collide with plugins.
- `pcall(require, name)` returns `false` instead of raising, so one broken module does not stop the rest. A table in `vim.g` is a copy: build a local list and assign it once.
- Time code with `vim.uv.hrtime()` (nanoseconds). `nvim --startuptime file`, `:scriptnames` and `:Lazy profile` show where startup goes.

### What you'll do
Run the cells to see the load order, the module cache, `ftplugin` and `pcall`. Then do the tasks: a modular layout, defensive loading and a helper that times `require` calls.

## Task 1
Write `files()` returning a dict of config files: `init.lua` (sets the leader to a space, then requires `config.options` and `config.keymaps`), `lua/config/options.lua` (`shiftwidth` 2 and `expandtab`) and `lua/config/keymaps.lua` (maps `<C-s>` in Normal mode to write the file).

## Task 2
Write `init_lua()` that tries to load the modules `good`, `broken` and `missing` with `pcall(require, name)` and stores the names that failed, in order, in the global variable `failed_modules`. Neovim must still start and `good` must be loaded.

## Task 3
Write `init_lua()` defining a global function `load_timed(names)` that requires each module and returns a list of `{ name = ..., ms = ... }`, slowest first. Measure with `vim.uv.hrtime()`.
