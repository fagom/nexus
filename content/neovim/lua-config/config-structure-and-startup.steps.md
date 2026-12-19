## 1
### init.lua, lua/, ftplugin and after

A Neovim configuration is a directory (`stdpath('config')`, usually `~/.config/nvim`), and **where a file lives decides when it runs**. The names are fixed by Neovim; you only choose what goes in them.

```text
~/.config/nvim/
  init.lua                  the entry point, run first
  lua/                      modules for require()
    config/options.lua      require('config.options')
    config/keymaps.lua      require('config.keymaps')
    plugins/*.lua           plugin specs, if you use lazy.nvim's import
  plugin/*.lua              sourced automatically at startup
  ftplugin/lua.lua          sourced when a buffer gets the filetype lua
  after/plugin/*.lua        sourced last, to override plugins
  after/ftplugin/*.lua      per filetype, last
  colors/*.lua              colour schemes
```

The first lab cell proves the order by making each file append its name to a variable. The result is `init,plugin,package,after,`: `init.lua` first, then the `plugin/` files of the configuration directory, then the `start` packages, then the `after/` files. This is why a setting in `init.lua` can be overridden by a plugin that loads later, and why a file in `after/` is the way to have the last word.

`ftplugin/lua.lua` is a different kind of file: it is not run at startup but whenever a buffer's filetype becomes `lua`, which the lab shows by `shiftwidth` going from 8 to 2 after `set filetype=lua`. Use it for per-language options and mappings (`vim.bo.shiftwidth = 2` is right there, since it is buffer-local). Because the file runs for every buffer of that type, buffer-local calls (`vim.bo`, `vim.keymap.set` with `buffer = true`, `vim.opt_local`) are the correct ones.

#### Modules and require

For a configuration of a few dozen lines, one `init.lua` is fine. Once it grows, split by topic, as in the first task: `init.lua` stays short and requires `config.options`, `config.keymaps` and so on, and each module is a file under `lua/config/`. A dotted name is a path, so `require('config.options')` loads `lua/config/options.lua`. A module either does its work when it is loaded (options, mappings) or returns a table of functions for others to call.

Three rules save trouble. **Namespace your modules**: put them under a directory such as `config` or your own name, because `require('utils')` will find the first `lua/utils.lua` on the whole runtimepath, which might belong to a plugin. **Set the leader before requiring** modules that create mappings, in `init.lua` itself. And **do not rely on load order that you did not write down**: if one module needs another, it should `require` it.

#### The module cache

`require` runs a module the first time and stores the result in the table `package.loaded`. Later `require`s of the same name return the stored value without running the file again. The lab's counter module increments a variable each time its file runs: two `require`s give 1, and after `package.loaded.counter = nil` the next `require` runs it again and the count is 2. That is why editing a module and calling `require` again changes nothing until you clear the cache or restart, and why reloading helpers for development (and plugin-reloading commands) clear entries from `package.loaded`.

## 2
### Modules, require and pcall

A configuration runs once, on every start, on every machine you use. A line that errors on one of them (a missing plugin on a fresh install, an option that exists only in a newer version) must not leave you with a half-working editor. Lua gives you the tool, and the habit is to use it where failure is plausible.

#### pcall

`pcall(f, ...)` calls `f` in protected mode and returns `true` plus its results, or `false` plus the error. Applied to `require`:

```lua
local ok, mod = pcall(require, 'optional.module')
if not ok then
  vim.notify('could not load optional.module: ' .. mod, vim.log.levels.WARN)
  return
end
mod.setup({})
```

Without `pcall`, an error halts `init.lua` at that line and **nothing after it runs**. That is the most common reason for a half-loaded configuration. With `pcall`, the failure is reported and the rest continues. The lab prints `[False, "module 'does.not.exist' not found:..."]`, and the second task builds the usual loop:

```lua
local failed = {}
for _, name in ipairs({ 'good', 'broken', 'missing' }) do
  local ok = pcall(require, name)
  if not ok then failed[#failed + 1] = name end
end
vim.g.failed_modules = failed
```

The check gives it a good module, one that calls `error`, and one that does not exist, and expects `['broken', 'missing']`. Note two things. A module that raises an error is treated like a missing one (both come back as `false`), and the message tells you which it was. And the list is built in a **local** table and assigned to `vim.g` once at the end: appending to `vim.g.failed_modules` would modify a copy, as lesson 1 explained.

#### Where to be defensive

Not everywhere: wrapping every line makes a configuration hard to read and hides real mistakes. Use `pcall` where failure is expected and harmless: optional plugins that may not be installed yet, modules that depend on the machine, calls into plugin APIs that change between versions. Leave plain `require` for your own modules that must exist, so that a typo is loud. Report with `vim.notify` (or collect messages and show them once at the end), so that a problem is visible and not silent. A related guard checks the editor version before using something new: `if vim.fn.has('nvim-0.10') == 1 then ... end`, or `vim.version()` for finer checks.

#### Trying a configuration safely

Two tools make experiments cheap. `nvim --clean` starts without your configuration and without plugins, the first step in finding whether a problem is yours or the editor's. And `NVIM_APPNAME=name nvim` makes Neovim use `~/.config/name`, `~/.local/share/name` and the matching state and cache directories, so you can keep several configurations side by side: your daily one, one for trying a distribution or a friend's setup, one for a bug report.

## 3
### Measuring startup

A slow start is annoying in a tool you open many times a day, and, unlike most performance problems, it is easy to measure, so do that first.

#### The log

`nvim --startuptime out.txt` starts the editor, writes a line for every file it sourced with the elapsed time, and quits when you do (`nvim --startuptime out.txt +q` quits at once). Open `out.txt` and look at the last column and at the biggest gaps between times: a few lines stand out, and they point at a plugin or a module. `:scriptnames` lists the files sourced in the current session in order, which answers "was my file even loaded?". With lazy.nvim, `:Lazy profile` shows the load time per plugin and the reason it loaded.

#### Timing your own code

Your configuration is code, and you can time it. The harder task asks for a helper that requires a list of modules and returns how long each took, slowest first:

```lua
local t0 = vim.uv.hrtime()          -- nanoseconds, from a monotonic clock
require(name)
local ms = (vim.uv.hrtime() - t0) / 1e6
```

The check provides a fast module, one that sleeps for 80 ms and one for 30 ms, and expects them in the order slow, medium, fast, with the slow one at about 80 ms or more. In a real configuration the slow thing is not a `sleep`: it is a plugin that is loaded eagerly and does work in its setup, a call that runs a shell command (`vim.fn.system`), reading a large file, or probing the network or a language runtime at startup. A tool is only as fast as the slowest thing you ask it to do before the first screen.

#### What usually helps

In rough order of effect: **lazy load** what is not needed on screen at once (the previous lesson); **avoid synchronous work in `init.lua`**, and use `vim.schedule` or `vim.defer_fn` for things that can wait until the editor is up; **remove plugins** you do not use, because the fastest plugin is the one that is not there; **enable the Lua loader cache** with `vim.loader.enable()` at the top of `init.lua`, which caches compiled Lua modules so that repeated starts skip the compile step; and **turn off built-in runtime plugins** you never use (the netrw file browser, for example, if you use another one) by setting the matching `vim.g.loaded_...` variable before they run. Change one thing, measure again, and keep only what helped.

#### Health and other diagnostics

`:checkhealth` runs checks and reports problems with providers, plugins and the environment, and plugins add their own sections. `:messages` shows past errors. `:verbose` shows where something was set. `vim.print(vim.api.nvim_list_runtime_paths())` shows what is loaded. `nvim -V1` and higher verbosity levels print what Neovim is doing when a file does not behave as you expect.

#### Putting it together

By now your configuration has the shape that most experienced users' have: a short `init.lua`, modules by topic under a namespace, `ftplugin` for per-language settings, plugin specs in their own files, defensive loading where failure is plausible, and a habit of measuring before changing. Nothing in it is exotic, and because you wrote it from scratch, you can read any distribution's or friend's configuration, take what you like and leave the rest. The labs let you check each claim against a real editor: the load order, the cache, `ftplugin`, the pcall loop, and real timings.
