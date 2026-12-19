# %% [task] Harder: list the closed folds
# Write `closed_folds(e)`. The editor holds Python-like code indented by **four** spaces. Turn on indent folding, close every fold, and **return**
# a list of `(first_line, last_line)` pairs, one for each closed fold, in order. Remember that indent folds count levels in `shiftwidth` units.
# %% [starter]
def closed_folds(e):
    return []
# %% [hint]
# `:set foldmethod=indent shiftwidth=4`, then `zM`. `vim.fn.foldclosed(l)` is the first line of the closed fold containing line `l`, or -1; `foldclosedend(l)` is its last line.
# %% [solution]
def closed_folds(e):
    e.cmd("set foldmethod=indent shiftwidth=4")
    e.keys("zM")
    return [tuple(p) for p in e.lua("""
        local out, l, last = {}, 1, vim.fn.line('$')
        while l <= last do
          local s = vim.fn.foldclosed(l)
          if s ~= -1 then
            local e = vim.fn.foldclosedend(l)
            out[#out + 1] = {s, e}
            l = e + 1
          else
            l = l + 1
          end
        end
        return out""")]
# %% [check]
import nexus_lab
t = nexus_lab.nvim("def f():\n    a = 1\n    b = 2\ndef g():\n    c = 3\n    d = 4\n    e = 5\nx = 0\n")
assert closed_folds(t) == [(2, 3), (5, 7)], closed_folds(t)
