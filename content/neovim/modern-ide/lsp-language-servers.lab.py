# %% [lab] 40 | Talk to a real language server
# %%
import nexus_lab

# nexus_lab.TODO_LSP_SERVER is a small real server: it speaks JSON-RPC on stdio and offers diagnostics (a warning on every TODO),
# hover, go to definition and formatting. Neovim starts it exactly as it would start lua-language-server or pyright.
CONFIG = {"init.lua": """
vim.api.nvim_create_autocmd('FileType', {
  pattern = 'lua',
  callback = function()
    vim.lsp.start({ name = 'todo-ls', cmd = { 'python3', vim.fn.getcwd() .. '/server.py' }, root_dir = vim.fn.getcwd() })
  end,
})
"""}
APP = "local function greet(name)\n  return 'hi ' .. name   \nend\n\ngreet('you') -- TODO call it\n"
e = nexus_lab.Nvim("", config=CONFIG, files={"server.py": nexus_lab.TODO_LSP_SERVER, "app.lua": APP})
e.cmd("edit app.lua")
WAIT = "vim.wait(4000, function() return %s end)"
e.lua(WAIT % "#vim.lsp.get_clients({ bufnr = 0 }) > 0")
print("clients:", e.lua("return vim.tbl_map(function(c) return c.name end, vim.lsp.get_clients({ bufnr = 0 }))"))
print("can hover/define/format:", e.lua("local c = vim.lsp.get_clients({ bufnr = 0 })[1].server_capabilities; return {c.hoverProvider, c.definitionProvider, c.documentFormattingProvider}"))
# %%
# Diagnostics are pushed by the server and stored by vim.diagnostic.
e.lua(WAIT % "#vim.diagnostic.get(0) > 0")
print(e.lua("local d = vim.diagnostic.get(0)[1]; return { d.lnum, d.col, d.message, d.source, d.severity }"))
# %%
# A request: hover on the word under the cursor.
e.cmd("call cursor(5, 2)")
print(e.lua("local r = vim.lsp.buf_request_sync(0, 'textDocument/hover', vim.lsp.util.make_position_params(), 3000); return r[next(r)].result.contents.value"))
# %%
# Go to definition: the cursor jumps to where greet is declared.
e.cmd("call cursor(5, 2)")
e.lua("vim.lsp.buf.definition()"); e.lua(WAIT % "vim.api.nvim_win_get_cursor(0)[1] ~= 5")
print("cursor now at (line, column):", e.cursor)
# %%
# Formatting asks the server for edits and applies them.
print("before:", e.lines[1].__repr__())
e.lua("vim.lsp.buf.format({ async = false, timeout_ms = 3000 })")
print("after :", e.lines[1].__repr__())
# %% [task] Start the server
# Write `init_lua()` returning an `init.lua` that starts the language server for every Lua buffer. Use a `FileType` autocommand for `lua` that calls `vim.lsp.start` with a name, the command `{ 'python3', <cwd>/server.py }`
# and `root_dir = vim.fn.getcwd()`.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# `vim.api.nvim_create_autocmd('FileType', { pattern = 'lua', callback = function() vim.lsp.start({ ... }) end })`. The server file is `server.py` in the working directory.
# %% [solution]
def init_lua():
    return """
vim.api.nvim_create_autocmd('FileType', {
  pattern = 'lua',
  callback = function()
    vim.lsp.start({
      name = 'todo-ls',
      cmd = { 'python3', vim.fn.getcwd() .. '/server.py' },
      root_dir = vim.fn.getcwd(),
    })
  end,
})
"""
# %% [check]
import nexus_lab
APP = "local x = 1 -- TODO later\nlocal y = 2\n"
t = nexus_lab.Nvim("", config={"init.lua": init_lua()}, files={"server.py": nexus_lab.TODO_LSP_SERVER, "app.lua": APP})
t.cmd("edit app.lua")
t.lua("vim.wait(5000, function() return #vim.lsp.get_clients({ bufnr = 0 }) > 0 end)")
assert t.lua("return #vim.lsp.get_clients({ bufnr = 0 })") == 1, "the server should be attached to the Lua buffer"
t.lua("vim.wait(5000, function() return #vim.diagnostic.get(0) > 0 end)")
assert t.lua("return #vim.diagnostic.get(0)") == 1, "the server should report the TODO"
t.cmd("enew"); t.cmd("set filetype=text")
assert t.lua("return #vim.lsp.get_clients({ bufnr = 0 })") == 0, "a text buffer must not get the Lua server"
# %% [task] Keymaps on attach
# Write `init_lua()` that sets the leader to a space, starts the server for Lua buffers, and in an `LspAttach` autocommand creates **buffer-local** Normal-mode mappings: `K` for `vim.lsp.buf.hover`,
# `gd` for `vim.lsp.buf.definition`, and `<leader>f` for formatting (`vim.lsp.buf.format`), each with a `desc`.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# In the `LspAttach` callback the argument has `buf`: `vim.keymap.set('n', 'K', vim.lsp.buf.hover, { buffer = args.buf, desc = 'Hover' })`. For the format key wrap the call in a function so that no event argument is passed.
# %% [solution]
def init_lua():
    return """
vim.g.mapleader = ' '
vim.api.nvim_create_autocmd('FileType', {
  pattern = 'lua',
  callback = function()
    vim.lsp.start({ name = 'todo-ls', cmd = { 'python3', vim.fn.getcwd() .. '/server.py' }, root_dir = vim.fn.getcwd() })
  end,
})
vim.api.nvim_create_autocmd('LspAttach', {
  callback = function(args)
    local opts = function(desc) return { buffer = args.buf, desc = desc } end
    vim.keymap.set('n', 'K', vim.lsp.buf.hover, opts('Hover'))
    vim.keymap.set('n', 'gd', vim.lsp.buf.definition, opts('Go to definition'))
    vim.keymap.set('n', '<leader>f', function() vim.lsp.buf.format({ async = false }) end, opts('Format'))
  end,
})
"""
# %% [check]
import nexus_lab
APP = "local function greet(name)\n  return name\nend\n\ngreet('you')\n"
t = nexus_lab.Nvim("", config={"init.lua": init_lua()}, files={"server.py": nexus_lab.TODO_LSP_SERVER, "app.lua": APP})
t.cmd("edit app.lua")
t.lua("vim.wait(5000, function() return #vim.lsp.get_clients({ bufnr = 0 }) > 0 end)")
t.lua("vim.wait(2000, function() return vim.fn.maparg('gd', 'n') ~= '' end)")
for lhs in ("K", "gd", "<leader>f"):
    info = t.lua(f"local i = vim.fn.maparg('{lhs}', 'n', false, true); return {{ buffer = i.buffer, desc = i.desc }}")
    assert info and info.get("buffer") == 1, f"{lhs} should be a buffer-local mapping"
    assert info.get("desc"), f"give {lhs} a desc"
t.cmd("call cursor(5, 2)")
t.keys("gd")
t.lua("vim.wait(4000, function() return vim.api.nvim_win_get_cursor(0)[1] ~= 5 end)")
assert t.cursor[0] == 1, f"gd should jump to the definition, cursor is at {t.cursor}"
t.cmd("enew")
assert t.eval("maparg('K', 'n')") == "", "the mappings must not exist in buffers without a server"
