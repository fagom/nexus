# %% [task] Harder: format on save
# Write `init_lua()` that starts the server for Lua buffers and formats the buffer with the language server **before every write**, in an augroup named `lsp_format` created with `clear = true`. Buffers without a client that can format must be left alone.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Event `BufWritePre`. In the callback list the clients with `vim.lsp.get_clients({ bufnr = args.buf })` and look for `c.server_capabilities.documentFormattingProvider`. If one exists call `vim.lsp.buf.format({ bufnr = args.buf, async = false, timeout_ms = 3000 })`. It must be synchronous so that the text is formatted before it is written.
# %% [solution]
def init_lua():
    return """
vim.api.nvim_create_autocmd('FileType', {
  pattern = 'lua',
  callback = function()
    vim.lsp.start({ name = 'todo-ls', cmd = { 'python3', vim.fn.getcwd() .. '/server.py' }, root_dir = vim.fn.getcwd() })
  end,
})
local group = vim.api.nvim_create_augroup('lsp_format', { clear = true })
vim.api.nvim_create_autocmd('BufWritePre', {
  group = group,
  callback = function(args)
    for _, c in ipairs(vim.lsp.get_clients({ bufnr = args.buf })) do
      if c.server_capabilities.documentFormattingProvider then
        vim.lsp.buf.format({ bufnr = args.buf, async = false, timeout_ms = 3000 })
        return
      end
    end
  end,
})
"""
# %% [check]
import nexus_lab
files = {"server.py": nexus_lab.TODO_LSP_SERVER, "app.lua": "local x = 1 -- TODO\nlocal y = 2   \n", "notes.txt": "keep  \n"}
t = nexus_lab.Nvim("", config={"init.lua": init_lua()}, files=files)
t.cmd("edit app.lua")
t.lua("vim.wait(5000, function() return #vim.lsp.get_clients({ bufnr = 0 }) > 0 end)")
t.cmd("write")
assert t.read("app.lua") == "local x = 1 -- TODO\nlocal y = 2\n", f"Got {t.read('app.lua')!r}"
t.cmd("edit notes.txt"); t.keys("A!<Esc>"); t.cmd("write")
assert t.read("notes.txt") == "keep  !\n", f"A buffer without a server must be written as it is, got {t.read('notes.txt')!r}"
n = t.lua("return #vim.api.nvim_get_autocmds({ group = 'lsp_format', event = 'BufWritePre' })")
assert n == 1, f"Expected one autocommand in the lsp_format group, got {n}"
