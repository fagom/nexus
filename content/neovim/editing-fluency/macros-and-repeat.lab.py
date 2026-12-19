# %% [lab] 30 | Record and replay
# %%
import nexus_lab

e = nexus_lab.nvim("apple\nbanana\ncherry\ndate\n")
e.keys('qa0i- <Esc>jq')        # record: prefix this line, then move down
print("register a:", repr(e.reg("a")))
print(e.lines)
# %%
e.keys("@a"); print("@a  ->", e.lines)
e.keys("@@"); print("@@  ->", e.lines)
# %%
# A count plays it several times. The last run's j fails on the last line, which just stops it.
e.set_text("one\ntwo\nthree\nfour\nfive\n")
e.keys('qa0i- <Esc>jq')
e.keys("3@a")
print(e.lines)
# %%
# :normal runs keys on each line of a range.
e.set_text("a\nb\nc\n")
e.cmd("%normal A;")
print(e.lines)
e.cmd("2,3normal I> ")
print(e.lines)
# %% [task] Quote every line
# Write `keys()` for the lines `apple`, `banana`, `cherry` with the cursor on line 1. Turn each into `"apple",` (wrapped in
# double quotes, with a comma after). Record a macro for line 1 and replay it for the other lines. At most 24 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Start the macro with `0`, insert the opening quote, append the closing quote and comma with `A`, and end with `j`. Then replay with `2@a`.
# %% [solution]
def keys():
    return 'qa0i"<Esc>A",<Esc>jq2@a'
# %% [check]
import nexus_lab
t = nexus_lab.nvim("apple\nbanana\ncherry\n")
t.keys(keys())
assert t.lines == ['"apple",', '"banana",', '"cherry",'], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 24
# %% [task] Indent a range without a macro
# Write `keys()` that adds the text `// ` at the start of **lines 2 to 4** of a five-line buffer, without recording
# a macro or using a count. Return an Ex command, ending with `<CR>`. `:normal` is the tool.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `:2,4normal I// ` runs `I// ` (insert at the start of the line) on each line of the range.
# %% [solution]
def keys():
    return ":2,4normal I// <CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("a\nb\nc\nd\ne\n")
t.keys(keys())
assert t.lines == ["a", "// b", "// c", "// d", "e"], f"Got {t.lines}"
