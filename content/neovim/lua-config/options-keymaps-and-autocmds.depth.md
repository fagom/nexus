## When things run

Neovim reads `init.lua` once, at startup, before it loads plugins and before it reads the files you named on the command line. Options you set there become the defaults for every buffer created afterwards. Buffer-local options (`shiftwidth`, `expandtab`) are set on the buffer that exists at that moment, which is why a global-looking `vim.opt` line works for all later buffers (it sets the global value that new buffers inherit) but `vim.bo` in `init.lua` affects only the first, empty one. Filetype scripts then run when a buffer gets its `filetype`, and they may override what you set, which is the usual reason an option "does not stick". `:verbose set option?` names the file that last changed it.

Mappings are stored in tables per mode and per scope (global or buffer-local), and the editor matches the longest typed prefix that is a complete mapping, waiting `timeoutlen` milliseconds when a longer one is possible. Function mappings are called with no arguments, and, when the mapping is an `expr` one, their return value is used as keys. A mapping defined in a buffer overrides a global one with the same left side. Autocommands are stored per event and per group; when an event fires, matching autocommands run in the order they were defined, and any of them may change what the later ones see.

## Options for both ways of writing

`vim.keymap.set` is a thin wrapper over `nvim_set_keymap` and `nvim_buf_set_keymap`. It accepts a Lua function and registers it as a callback, and it fills in `noremap` for you. The `<cmd>` form of the right side runs the command without switching to Command-line mode, so the mode and the screen do not flicker, and it works the same from Insert and Visual mode. Older configurations contain `'<cmd>lua something()<cr>'`; a function mapping replaces that. Note that `<silent>` is `silent = true` here.

## Decisions and trade-offs

**Where mappings live.** Putting every mapping in one file makes conflicts easy to see. Putting a plugin's mappings next to its configuration keeps them together and lets a lazy loader create them on the first use (the next lesson). A common compromise is general mappings in one module and plugin mappings in the plugin's spec.

**Autocommand or ftplugin.** An autocommand on `FileType` is quick and keeps everything in one file, but it runs on each buffer and is easy to duplicate. A file in `ftplugin/<type>.lua` is sourced by Neovim for that type, needs no group, and is the idiomatic place for per-language options and mappings. Use autocommands for events that are not about a filetype (writes, yanks, focus changes).

**Lua callback or Ex command string.** A callback can take the event table, use locals and close over state, and is easier to test. A command string is shorter for one-liners and can be inspected with `:autocmd`. Prefer callbacks once anything more than one command is involved.

**Leader choice.** Space is popular because it is easy to reach with either thumb and has little use in Normal mode (it moves right by default). The cost is a slight delay when you press it and then pause. If you use many two-key groups, a which-key style plugin helps you remember them. Whatever you choose, set it once, at the top, and do not change it between files.

**How many options.** Every option you add is something to maintain and to explain to a colleague at a shared terminal. Keep the list short and justified, and be sceptical of long "sensible defaults" lists copied from the internet: many are already the defaults (`:help nvim-defaults` lists them), and a few interact in ways that you will not notice until much later.

## How it fails

The common failures: **setting `mapleader` after the mappings** that use it; **a mapping on a key that you needed**; **recursive mappings** from `remap = true` or old `:map` commands; **duplicate autocommands** from a missing group or `clear = false`; **an autocommand that errors** on every event, flooding the screen (a callback that raises disables nothing, it just prints an error each time, so check `:messages`); **a pattern that does not match** (`FileType` patterns are filetype names, `BufWritePre` patterns are file globs; mixing them up is common); **an option set before a filetype plugin overrides it**; and **timeouts**, where a short mapping that is also a prefix of a longer one seems slow. A function mapping that depends on `vim.v.count1` can also surprise you: the count is consumed by the mapping, so if the callback sends keys with `normal`, it must pass the count itself.

## In production

A day-to-day configuration of this kind is a few dozen lines and a handful of groups, and most people keep it in a Git repository so that a new machine is a `git clone` away. Teams sometimes share a base (for example an `editorconfig` file, which Neovim reads natively, rather than editor-specific indentation settings) so that formatting settings come from the project and not from each person's configuration. Autocommands are a good place for hygiene (trim whitespace, restore the cursor, create directories) but should be conservative: a trim-on-save on a file with intentional trailing spaces, such as Markdown line breaks, damages it silently, so restrict the pattern or use a formatter that understands the format. When something misbehaves, `nvim --clean` tells you whether it is your configuration or the editor, and bisecting the file (comment out half, test, repeat) finds the culprit in a few steps.

## Interview angles

Typical prompts are: "set up a leader key and a mapping", "run something on save", "why use an augroup?" and "what is the difference between `map` and `noremap`?". The answer to the last is that a plain `map` is recursive, so its right side can trigger other mappings, while `noremap` and `vim.keymap.set` are not, which prevents loops and surprises. For the augroup question, explain duplication on re-source and the `clear = true` fix. A good extra is knowing `:verbose` and `desc`: it shows that you debug configuration by asking the editor where a setting came from rather than by guessing. If asked to design a configuration for a team, point out that project-level conventions belong in the project (`.editorconfig`, a formatter, a linter configuration) so that they are the same in every editor, and that personal mappings stay personal.
