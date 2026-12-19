# %% [task] Harder: a completion source
# Write `init_lua()` that defines the global function `mycomplete(findstart, base)` for `completefunc`, and sets `completefunc` to it. It must complete from the words `function`, `foreach`, `format`, `return`: `findstart = 1` returns the column where the word before the cursor starts
# (zero-based), and `findstart = 0` returns the words that start with `base`, sorted.
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# For `findstart == 1`, take the text before the cursor (`vim.api.nvim_get_current_line():sub(1, vim.fn.col('.') - 1)`) and subtract the length of its trailing word characters (`before:match('%w*$')`). Set the option with `vim.opt.completefunc = 'v:lua.mycomplete'`.
# %% [solution]
def init_lua():
    return """
function _G.mycomplete(findstart, base)
  if findstart == 1 then
    local before = vim.api.nvim_get_current_line():sub(1, vim.fn.col('.') - 1)
    return #before - #before:match('%w*$')
  end
  local out = {}
  for _, w in ipairs({ 'function', 'foreach', 'format', 'return' }) do
    if vim.startswith(w, base) then out[#out + 1] = w end
  end
  table.sort(out)
  return out
end
vim.opt.completefunc = 'v:lua.mycomplete'
"""
# %% [check]
import nexus_lab
t = nexus_lab.Nvim("x \n", config={"init.lua": init_lua()})
assert t.lua("return vim.o.completefunc") == "v:lua.mycomplete"
t.press("Afo")
assert t.lua("return mycomplete(1, '')") == 2, f"The word starts at column 2, got {t.lua('return mycomplete(1, \"\")')}"
t.press("<Esc>")
assert t.lua("return mycomplete(0, 'fo')") == ["foreach", "format"], f"Got {t.lua('return mycomplete(0, \"fo\")')}"
assert t.lua("return mycomplete(0, 're')") == ["return"]
assert t.lua("return mycomplete(0, 'zz')") in ([], {})
t.set_text("x \n"); t.keys("Afo<C-x><C-u><Esc>")
assert t.lines == ["x foreach"], f"Got {t.lines}"
