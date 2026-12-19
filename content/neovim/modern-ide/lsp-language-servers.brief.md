### What this is about
The Language Server Protocol gives Neovim IDE features through a separate server program. You start a real (small) language server from `vim.lsp.start`, read its diagnostics, send requests such as hover, definition and format, and create keymaps when a server attaches.

### What you need to know
- `vim.lsp.start({ name, cmd, root_dir })` starts the server (or reuses it) and attaches the current buffer. Start it from a `FileType` autocommand.
- `vim.lsp.get_clients({ bufnr = 0 })` lists clients. Servers push diagnostics into `vim.diagnostic` (zero-based lines and columns, severity 1 = error, 2 = warning).
- Requests: `vim.lsp.buf.hover()`, `definition()`, `format({ async = false })`. They are asynchronous, so scripts wait with `vim.wait(ms, predicate)`.
- `LspAttach` fires when a client attaches; its argument has `buf`. Create mappings there with `{ buffer = args.buf }`.

### What you'll do
Run the cells to attach the server, read its diagnostics, hover, jump to a definition and format. Then do the tasks: start the server per filetype, create buffer-local keymaps on attach, and format on save.

## Task 1
Write `init_lua()` returning an `init.lua` that starts the server for every Lua buffer with a `FileType` autocommand (`vim.lsp.start` with a name, the command `{ 'python3', <cwd>/server.py }` and `root_dir = vim.fn.getcwd()`).

## Task 2
Write `init_lua()` that sets the leader to a space, starts the server for Lua buffers and, in an `LspAttach` autocommand, creates buffer-local Normal-mode mappings: `K` for hover, `gd` for definition and `<leader>f` for format, each with a `desc`.

## Task 3
Write `init_lua()` that starts the server for Lua buffers and formats with the language server **before every write**, in an augroup named `lsp_format` created with `clear = true`. Buffers without a client that can format must be left alone.
