## Completion

The built-in popup is driven by functions. `completefunc` is called twice: with `findstart = 1` to ask where the word starts, and with `findstart = 0` and the typed prefix to get the candidates. Plugins add automatic popups, fuzzy matching and several sources.

## Formatting

A formatter reads text and prints formatted text. Run it with `vim.system`, check the exit code, compare with the buffer, and only then replace the lines. `conform.nvim` is a plugin that does this for many formatters.

## Linting

A linter prints problems, usually as `file:line:col: message`. Parse each line into a diagnostic and give the list to `vim.diagnostic.set`. `nvim-lint` is a plugin that does this for many linters.
