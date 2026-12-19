### What this is about
Lua is Neovim's scripting language, and the `vim` table connects it to the editor. You read and set options and variables, call Vimscript functions and the API, and handle errors, against a real headless Neovim.

### What you need to know
- `vim.o`/`vim.opt` set options like `:set`; `vim.bo` and `vim.wo` are buffer and window local; `vim.go` is global only. Variables live in `vim.g`, `vim.b` and `vim.w`, and tables you read from them are copies.
- `vim.fn.name(...)` calls a Vimscript function (booleans come back as `0` and `1`, and `0` is true in Lua). `vim.api.nvim_*` is the typed API, which uses zero-based, end-exclusive line numbers.
- `pcall(f, ...)` returns `true, result` or `false, error`.

### What you'll do
Run the cells to see the three option scopes, the copy behaviour of `vim.g` and `pcall` at work. Then do the tasks: set options for one buffer, summarise a buffer through the API, and collect its distinct words.

## Task 1
Write `lua_code()` returning Lua that, for the **current buffer only**, sets `shiftwidth` to 2 and turns `expandtab` on, and sets the global variable `theme` to `'dark'`. Global option values must stay unchanged.

## Task 2
Write `lua_code()` returning Lua that **returns** `{count = N, longest = L}`: the number of lines in the current buffer and the length of the longest line. Use `vim.api.nvim_buf_get_lines`.

## Task 3
Write `lua_code()` returning Lua that **returns** the list of distinct words in the buffer (split on whitespace), sorted alphabetically.
