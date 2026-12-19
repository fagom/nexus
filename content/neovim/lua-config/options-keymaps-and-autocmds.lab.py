# %% [lab] 35 | A real init.lua
# %%
import nexus_lab

CONFIG = {"init.lua": """
vim.g.mapleader = ' '
vim.opt.number = true
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.keymap.set('n', '<leader>x', 'ihello <Esc>', { desc = 'say hello' })
vim.keymap.set('i', 'jk', '<Esc>', { desc = 'leave Insert mode' })
vim.api.nvim_create_user_command('Shout', function(o) vim.api.nvim_set_current_line(string.upper(o.args)) end, { nargs = 1 })
"""}
e = nexus_lab.Nvim("world\n", config=CONFIG)
print("options:", e.lua("return {vim.o.number, vim.o.ignorecase, vim.g.mapleader}"))
# %%
# <leader> is the space bar here, so <leader>x is Space then x.
e.keys(" x"); print(e.lines)
e.set_text("")
e.keys("ifoojk"); print(e.lines, e.mode)           # jk left Insert mode
print(e.lua("return vim.fn.maparg('<leader>x', 'n', false, true).desc"))
# %%
# A user command with an argument.
e.cmd("Shout whisper"); print(e.lines)
# %%
# An autocommand in a group. Creating the group again with clear = true empties it first.
e.set_text("alpha beta\n")
SETUP = """
local g = vim.api.nvim_create_augroup('demo', { clear = true })
vim.api.nvim_create_autocmd('TextYankPost', { group = g, callback = function() vim.g.yanked = vim.fn.getreg('"') end })
"""
e.lua(SETUP); e.lua(SETUP)                         # run it twice on purpose
e.keys("yw")
print("yanked:", repr(e.eval("g:yanked")), "| autocommands in the group:", e.lua("return #vim.api.nvim_get_autocmds({ group = 'demo' })"))
# %% [task] The first settings
# Write `init_lua()` returning the text of an `init.lua` that: sets the leader key to a space; turns on `number` and `relativenumber`; turns on both
# `ignorecase` and `smartcase`; and maps `<leader>w` in Normal mode to write the file, with a description.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# `vim.g.mapleader = ' '` first. Then `vim.opt.number = true` and so on. The mapping is `vim.keymap.set('n', '<leader>w', '<cmd>write<cr>', { desc = '...' })`.
# %% [solution]
def init_lua():
    return """
vim.g.mapleader = ' '
vim.opt.number = true
vim.opt.relativenumber = true
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.keymap.set('n', '<leader>w', '<cmd>write<cr>', { desc = 'Save file' })
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("hello\n", config={"init.lua": init_lua()})
assert t.lua("return vim.g.mapleader") == " ", "the leader should be a space"
for opt in ("number", "relativenumber", "ignorecase", "smartcase"):
    assert t.lua(f"return vim.o.{opt}") is True, f"{opt} should be on"
info = t.lua("return vim.fn.maparg('<leader>w', 'n', false, true)")
assert info and info.get("desc"), "give the mapping a desc"
t.cmd("file out.txt")
t.keys("A!<Esc>")
t.keys(" w")
assert t.read("out.txt") == "hello!\n", f"The mapping should write the file, got {t.read('out.txt')!r}"
# %% [task] Trim whitespace on save
# Write `init_lua()` so that, whenever a file is written, trailing whitespace is removed from every line first. Use an augroup created with `clear = true`
# named `trim`, so that running the file twice does not create two autocommands.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Event `BufWritePre`. In the callback run `vim.cmd([[keeppatterns %s/\s\+$//e]])`. Save and restore the cursor with `vim.fn.winsaveview()` and `winrestview()` so that it does not jump.
# %% [solution]
def init_lua():
    return r"""
local group = vim.api.nvim_create_augroup('trim', { clear = true })
vim.api.nvim_create_autocmd('BufWritePre', {
  group = group,
  pattern = '*',
  callback = function()
    local view = vim.fn.winsaveview()
    vim.cmd([[keeppatterns %s/\s\+$//e]])
    vim.fn.winrestview(view)
  end,
})
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("", config={"init.lua": init_lua()}, files={"a.txt": "x  \ny \nz\n"})
t.cmd("edit a.txt")
t.keys("G")
t.cmd("write")
assert t.read("a.txt") == "x\ny\nz\n", f"Got {t.read('a.txt')!r}"
assert t.cursor[0] == 3, "the cursor should stay where it was"
t.lua("dofile(vim.fn.stdpath('config') .. '/init.lua')")
n = t.lua("return #vim.api.nvim_get_autocmds({ group = 'trim', event = 'BufWritePre' })")
assert n == 1, f"Sourcing the file again left {n} autocommands, use clear = true"
