# %% [task] Harder: distinct words
# Write `lua_code()` returning Lua source that **returns** the list of distinct words in the current buffer (split on whitespace), sorted alphabetically.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# `vim.split(line, '%s+', { trimempty = true })` splits a line into words. Keep a `seen` table so that each word is added once, then `table.sort(words)`.
# %% [solution]
def lua_code():
    return """
local seen, words = {}, {}
for _, line in ipairs(vim.api.nvim_buf_get_lines(0, 0, -1, false)) do
  for _, w in ipairs(vim.split(line, '%s+', { trimempty = true })) do
    if not seen[w] then
      seen[w] = true
      words[#words + 1] = w
    end
  end
end
table.sort(words)
return words
"""
# %% [check]
import nexus_lab
for text, want in (("the cat\nthe dog  sat\n\ncat\n", ["cat", "dog", "sat", "the"]), ("b a\nc\n", ["a", "b", "c"])):
    t = nexus_lab.nvim(text)
    got = t.lua(lua_code())
    assert got == want, f"Got {got}, expected {want}"
