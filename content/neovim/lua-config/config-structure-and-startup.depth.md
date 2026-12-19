## How startup proceeds

Neovim starts by setting defaults, then looks for your configuration: `init.lua` (or `init.vim`) in `stdpath('config')`, and the `-u` argument can name a different file or `NONE`/`NORC` to skip it. After running it, the editor sources the `plugin/` files found by walking the runtimepath, handles `start` packages, loads the `after/` directories, reads the files named on the command line, fires `VimEnter`, and draws the first screen. Filetype detection and `ftplugin` run when a buffer is created. Many of the editor's own features are runtime plugins in this same process (the netrw file browser, the matching-pairs highlight, the `tohtml` command), which is why they can be turned off with `vim.g.loaded_<name> = 1` before they run: each one checks its own variable and returns early.

`require` is implemented by Lua's package system with a Neovim loader added: it searches `lua/` on the runtimepath, runs the file as a chunk and stores the result in `package.loaded[name]`. If a chunk returns nothing, `true` is stored. The `vim.loader` module replaces the searcher with one that keeps a byte-code cache on disk keyed by file path and modification time, so that unchanged modules skip parsing on later starts. It speeds up configurations with many modules, and costs a little disk space; it can also be the reason an edit appears not to apply if a stale cache is involved, in which case `vim.loader.reset()` or deleting the cache directory fixes it.

## What the numbers mean

A startup log has two kinds of rows: the time of each file's own sourcing, and cumulative times that include everything it triggered. When you read `--startuptime` output, look at the self time. A plugin whose `plugin/` file takes 0.1 ms but whose `setup()` takes 80 ms does not show in the first column; it shows only in a profile of your configuration. A single run is also noisy: the first start after a reboot reads files from disk, and later ones are served from the file cache. Compare several runs, and compare like with like (same terminal, same files on the command line, same load on the machine).

## Decisions and trade-offs

**One file or many.** A single file is easier to search and to paste into a bug report. Many modules are easier to navigate and let lazy loading and `pcall` work at module granularity. A pragmatic split is by topic (options, keymaps, autocommands, plugins) with each file short enough to read in one screen.

**Distribution or your own.** A distribution such as kickstart.nvim, LazyVim, AstroNvim or NvChad gives a complete setup quickly and a lot to learn from. A configuration of your own costs time at the start and you understand every line. This course teaches the second route; the sensible hybrid is to read a distribution, borrow the parts you understand, and keep your own `init.lua` small.

**Defensive loading everywhere or in a few places.** Protect optional and machine-specific parts; keep your core strict. A core that silently skips errors will drift into a broken state that you do not notice until you need it.

**Startup time or first-use latency.** Lazy loading moves cost from startup to the first use of a feature. For a feature you open ten times a day that is a trade you can feel; for one used weekly it is free. Decide per feature, and do not optimise a number that nobody notices.

## How it fails

Failures here are mostly silent. **A module name collision** with a plugin's module gives you the wrong code. **A stale cache** (the `package.loaded` entry, or the loader's disk cache) hides an edit. **A file in the wrong place** (`plugins/` instead of `plugin/`, `ftplugin/lua.lua` spelled `ft-plugin`) is simply never loaded, and `:scriptnames` is the fastest check. **A circular `require`** (A requires B, B requires A) returns a half-initialised module or loops until a stack error. **An error in `init.lua`** halts the file at that point. **An option set in `init.lua`** is overridden by a later file in `after/` or by a filetype script. **Timing code that measures the wrong thing**, such as wall time on a machine that is busy, or only the first `require`, hides the real cost. And **over-optimisation**: moving to a heavy lazy-loading scheme to save 30 ms that nobody notices is complexity bought at a bad price.

## In production

Treat the configuration like a small software project. Keep it in Git with the lockfile, give it a short README with bootstrap steps and the tools it expects (a compiler for tree-sitter parsers, language servers, `ripgrep`, `git`), run `:checkhealth` on a new machine as the first step, and keep machine-specific values out of the shared files. Where the configuration is used on servers or in containers, have a minimal profile (a smaller `init.lua` that skips heavy plugins) selected by an environment variable or `NVIM_APPNAME`, so a remote edit is fast. For teams, keep project-specific formatting in the project (`.editorconfig`, formatters) rather than in anyone's editor configuration. Review the configuration now and then, deleting what you no longer use: a lean configuration starts faster, breaks less, and is easier to hand over.

## Interview angles

Likely questions are "how is your Neovim configuration organised?", "how do you debug a slow startup?" and "how do you keep a plugin failure from breaking the editor?". Strong answers describe the directory layout and the load order, name the tools (`--startuptime`, `:scriptnames`, `:Lazy profile`, `vim.loader`, `pcall`), and show a measure-first approach. A follow-up might ask what happens when two modules have the same name; the answer is the runtimepath search order and the namespacing habit. Another is how to test a change without risking your daily setup, for which `NVIM_APPNAME` and `nvim --clean` are the answer. The common thread interviewers want is that you treat your editor setup as code you can reason about, not as a pile of copied snippets.
