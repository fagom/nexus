# %% [lab] 35 | Search, list and change many files
# %%
import nexus_lab

files = {
    "a.py": "x = 1\n# TODO one\ny = 2\n",
    "b.py": "# TODO two\n",
    "c.py": "nothing\n",
    "notes.txt": "TODO not python\n",
}
e = nexus_lab.nvim("", files=files)
e.cmd("vimgrep /TODO/ *.py")
items = e.lua("""
    local out = {}
    for _, q in ipairs(vim.fn.getqflist()) do
      out[#out + 1] = vim.fn.bufname(q.bufnr) .. ":" .. q.lnum .. ": " .. q.text
    end
    return out""")
print(items)
# %%
# Walk the list.
e.cmd("cfirst"); print("first:", e.lua("return vim.fn.bufname() .. ':' .. vim.fn.line('.')"))
e.cmd("cnext");  print("next :", e.lua("return vim.fn.bufname() .. ':' .. vim.fn.line('.')"))
# %%
# Run a command at every entry, then at every file in the argument list.
e.cmd("cdo s/TODO/DONE/ | update")
print(e.read("a.py"), e.read("b.py"), sep="")
e.cmd("args *.py")
e.cmd("argdo %s/nothing/something/ge | update")
print(e.read("c.py"), end="")
# %%
# Folds. Indent folding counts levels in units of shiftwidth.
CODE = "def f():\n    a = 1\n    b = 2\ndef g():\n    c = 3\n    d = 4\n"
e.set_text(CODE)
e.cmd("set foldmethod=indent")
print("shiftwidth 8:", e.lua("return vim.fn.foldlevel(2)"))
e.cmd("set shiftwidth=4")
print("shiftwidth 4:", e.lua("return vim.fn.foldlevel(2)"))
e.keys("zM")
print("closed at line 2:", e.lua("return {vim.fn.foldclosed(2), vim.fn.foldclosedend(2)}"))
# %% [task] Find the TODOs
# Write `todo_locations(e)`. The editor's working folder has some `.py` files. Search them for the word `TODO` with Neovim and **return**
# the list of `"file:line"` strings, sorted, e.g. `["a.py:2", "b.py:1"]`. Files that are not `.py` must be ignored.
# %% [starter]
def todo_locations(e):
    return []
# %% [hint]
# `:vimgrep /TODO/ *.py` fills the quickfix list. `vim.fn.getqflist()` returns entries with `bufnr` and `lnum`; `vim.fn.bufname(bufnr)` gives the file name.
# %% [solution]
def todo_locations(e):
    e.cmd("vimgrep /TODO/ *.py")
    return sorted(e.lua("""
        local out = {}
        for _, q in ipairs(vim.fn.getqflist()) do
          out[#out + 1] = vim.fn.bufname(q.bufnr) .. ":" .. q.lnum
        end
        return out"""))
# %% [check]
import nexus_lab
t = nexus_lab.nvim("", files={"a.py": "x\n# TODO one\ny\n", "b.py": "# TODO two\n", "n.txt": "TODO nope\n", "c.py": "none\n"})
assert todo_locations(t) == ["a.py:2", "b.py:1"], todo_locations(t)
# %% [task] Replace in every file
# Write `replace_everywhere(e, old, new)`. The working folder has some `.txt` files. In **every** `.txt` file, replace each occurrence of the
# word `old` with `new` (plain text, all occurrences on each line) and save the files that changed. Files with no match must not be touched.
# %% [starter]
def replace_everywhere(e, old, new):
    pass
# %% [hint]
# `:args *.txt` sets the argument list. `:argdo %s/old/new/ge | update` changes each file and writes only if it changed.
# %% [solution]
def replace_everywhere(e, old, new):
    e.cmd("args *.txt")
    e.cmd(f"argdo %s/\\V{old}/{new}/ge | update")
# %% [check]
import nexus_lab, os
t = nexus_lab.nvim("", files={"a.txt": "red red\nblue\n", "b.txt": "no match\n", "c.txt": "a red door\n"})
before = os.stat(os.path.join(t.dir, "b.txt")).st_mtime_ns
replace_everywhere(t, "red", "green")
assert t.read("a.txt") == "green green\nblue\n", t.read("a.txt")
assert t.read("c.txt") == "a green door\n", t.read("c.txt")
assert os.stat(os.path.join(t.dir, "b.txt")).st_mtime_ns == before, "b.txt had no match and must not be rewritten"
