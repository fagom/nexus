### What this is about
What a plugin looks like on disk, how it takes options, and how users reach it. You build a small plugin (`hello`) with a module, a command with completion, and option validation, and the lab loads it into a real Neovim.

### What you need to know
- `lua/<name>/init.lua` is the code, `plugin/<name>.lua` defines commands and mappings and must stay cheap, `doc/<name>.txt` is help, `lua/<name>/health.lua` powers `:checkhealth`.
- `setup(opts)` merges with `vim.tbl_deep_extend('force', defaults, opts or {})` starting from the defaults every time; `vim.validate` reports `option: expected string, got number`.
- `nvim_create_user_command(name, fn, { nargs, complete, desc })`; test completion with `vim.fn.getcompletion('Hello A', 'cmdline')`. `<Plug>(name-action)` mappings need `remap = true` in the user's mapping.

### What you'll do
Run the cells to see the plugin load lazily, options merge, completion work and a `<Plug>` mapping fire. Then write the module, the command file and a stricter `setup`.

## Task 1
Write `module_source()` returning `lua/hello/init.lua` with `setup(opts)` and `greet(name)`. Defaults are `greeting = 'Hello'` and `punctuation = '!'`. `setup` merges over the defaults each time and accepts `nil`; `greet` works without `setup`.

## Task 2
Write `plugin_source()` returning `plugin/hello.lua` that defines `:Hello [name]`, appending `greet(name)` (default name `world`) at the end of the buffer, completing `Ada`, `Alan` and `Bob`, and not loading the module at startup.

## Task 3
Write `module_source()` returning a `lua/hello/init.lua` whose `setup` raises an error naming the option when `greeting` or `punctuation` is not a string, and an error naming the key when an option is unknown.
