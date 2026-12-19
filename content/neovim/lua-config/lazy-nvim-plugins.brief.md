### What this is about
How Neovim finds and loads plugins (packages, `start` and `opt`, `packadd`, the runtimepath), what a manager such as lazy.nvim adds, and how lazy loading works. The labs use local packages instead of the network and build the loading by hand.

### What you need to know
- A package is `site/pack/<group>/start/<name>` (loaded at startup) or `.../opt/<name>` (loaded by `:packadd <name>`). Loading adds the directory to the runtimepath and sources its `plugin/` files, and then its Lua modules can be `require`d.
- A lazy.nvim spec is `{ 'owner/repo', opts = {...}, cmd = ..., ft = ..., event = ..., keys = ... }`. `opts` goes to the plugin's `setup()`. `lazy-lock.json` pins the installed commits.
- Lazy loading is a stub (a command, an autocommand or a mapping) that loads the plugin, removes itself and repeats the request.

### What you'll do
Run the cells to see `start` and `opt` packages, `packadd`, `setup(opts)` and a command stub. Then do the tasks: load a plugin on its first command, load on a filetype, and write a small manager that handles both.

## Task 1
Write `init_lua()` so that the opt plugin `lazyone` is **not** loaded at startup, but is loaded the first time `:LazyOne` runs, and that run still executes the plugin's command. Afterwards `:LazyOne` is the plugin's real command.

## Task 2
Write `init_lua()` so that the opt plugin `lazyone` is loaded the first time a buffer gets filetype `markdown`, followed by `require('lazyone').setup({ name = 'md' })`. It must happen once and not for other filetypes.

## Task 3
Write `init_lua()` that defines a global function `lazy_setup(specs)`. Each spec has a `name` (an opt package) and optionally `cmd` or `ft`. No trigger: load now. `cmd`: load on the first run of that command and re-run it. `ft`: load once, on the first buffer with that filetype.
