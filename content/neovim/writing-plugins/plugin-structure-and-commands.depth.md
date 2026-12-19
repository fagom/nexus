## How Neovim finds plugin code

A plugin is found because its directory is on `runtimepath`. At startup Neovim sources `plugin/**/*.{vim,lua}` from every runtimepath entry, in order, after your `init.lua` has run, and `lua/` directories make `require` work because Neovim adds a searcher that looks for `lua/<module>.lua` and `lua/<module>/init.lua` in each entry. Packages in `pack/*/start/*` are added to the runtimepath automatically; those in `opt/` are added by `:packadd`. `after/` directories are placed at the end so that they can override. Because the search order follows the runtimepath, two plugins with the same `lua/<name>` collide silently: the first one on the path wins, and the second one's `require` returns the wrong module.

`require` caches by module name in `package.loaded`, which is why a plugin's `setup` can store state in module-level locals, and why reloading a module during development needs `package.loaded['hello'] = nil` before `require` again. Everything in `plugin/` runs once per session; code that must run per buffer belongs in `ftplugin/` or an autocommand, and code that depends on the user's configuration belongs in `setup`.

## Configuration design

Options flow in three layers: the plugin's defaults, the user's `setup` call (or `vim.g` variables), and per-buffer overrides (`vim.b`). Making the merge a pure function of the defaults and the user's table (so repeated `setup` calls give the same state) is what makes plugins predictable for lazy loaders, which may call `setup` more than once or after the plugin was already used. Validation belongs at the boundary: reject bad input in `setup`, not deep inside a callback that runs later when the cause is hard to see.

Documentation is part of the interface. Plugins that ship `doc/*.txt` are discoverable with `:help`, and tags such as `*hello-config*` let other help files link to them. `:checkhealth` gives support a standard first step and gives users a way to diagnose themselves.

## Decisions and trade-offs

**Setup required or optional.** A plugin that works with defaults and treats `setup` as optional is friendlier and survives lazy-loading mistakes. A plugin that requires `setup` can be simpler internally, but a missing call produces confusing errors unless you detect it and say so. The convention of requiring `setup` has caused many "it does nothing" reports; if you require it, make the first command fail with a message that says to call it.

**Commands or Lua API or both.** Commands are the user-facing entry points and are good for interactive use and mapping; the Lua API (`require('hello').greet(name)`) is what other plugins and users' functions call. Offering both, with commands as thin wrappers over the API, is the common and recommended pattern.

**`<Plug>` mappings or default keys.** `<Plug>` mappings leave the choice to the user and cannot conflict. Default keys help beginners but conflict and surprise. A good compromise is to offer defaults behind an option that is off or easy to turn off.

**Validation strictness.** Rejecting unknown keys catches typos but breaks when a newer config is used with an older plugin. Warn instead of erroring when compatibility matters, and error when correctness matters.

**Global or per-buffer state.** Global state is simple; per-buffer state is correct when behaviour differs between buffers. If you keep state in a module table indexed by buffer number, clean up on `BufWipeout`, or the table grows and stale ids appear.

## How it fails

The most common plugin bugs are **top-level work in `plugin/`** that slows every startup, **module name collisions**, **setup merging from the current options** rather than from the defaults, **options mutated by reference** so that two callers affect each other, **unvalidated options** that fail far from the cause, **commands that load the module eagerly** or that fail when called before `setup`, **completion functions that return unfiltered lists**, **`<Plug>` mappings used without `remap`**, **global mappings or autocommands created without an augroup** so that they duplicate when the file is sourced again, and **help files without tags** that make `:help` unusable. A plugin that is not tested in a clean configuration (`nvim -u NONE` plus its own directory) often hides a dependency on the author's settings.

## In production

Real plugins separate the three layers cleanly: a thin `plugin/` file for commands and mappings, a `config.lua` that owns defaults and validation, and feature modules loaded on demand. They provide a `health.lua`, a short README with a minimal configuration example, the help file, and a changelog. Their issue templates ask for `:checkhealth` output and the Neovim version. For compatibility they use `vim.fn.has('nvim-0.10')` or `vim.version` to select code paths and document the minimum supported version. When reviewing a plugin, read `plugin/` first: it tells you what runs at startup, and the answer should be almost nothing.

## Interview angles

You may be asked to "design the structure of a plugin that does X", and what is being checked is judgement: where each file goes and why, how options are merged and validated, why commands `require` lazily, how users bind keys without conflicts, and how you would document and diagnose it. Strong answers mention runtimepath and namespaces, `vim.tbl_deep_extend` with defaults reset on each setup, `vim.validate` messages that name the option, `<Plug>` mappings, `getcompletion` for testing completion, `:helptags`, `:checkhealth`, and the idea that a plugin must cost nothing until used. A follow-up such as "what breaks if two plugins use the same module name?" tests whether you know the load order and the shared namespace.
