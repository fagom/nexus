# %% [lab] 30 | Build edits from parts
# %%
import nexus_lab

e = nexus_lab.nvim('say("hello world") # greet\nconnect(host, port, timeout)\n')
e.keys("dw"); print(e.lines[0])
e.keys("u")
print("undone:", e.lines[0])
# %%
# Same operator, different motions.
for keys in ["df(", "dt(", "d$", "dd"]:
    e.keys("gg0" + keys)
    print(f"{keys:5}", e.lines)
    e.keys("u")
# %%
# Text objects work from anywhere inside, and some from before.
e.keys('gg0ci"bye<Esc>'); print(e.lines[0]); e.keys("u")
e.keys("jf(ci(<Esc>"); print(e.lines[1]); e.keys("u")
e.keys("jwdaw"); print(e.lines[1])
# %% [task] Change a quoted string
# Write `keys()` for the line `say("hello world")` with the cursor at column 1. Change the message so that the line is
# `say("bye")`. You may use at most 8 keys.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `ci"` changes the text inside the next pair of quotes on the line, even from before it.
# %% [solution]
def keys():
    return 'ci"bye<Esc>'
# %% [check]
import nexus_lab
t = nexus_lab.nvim('say("hello world")\nsay("other")\n')
t.keys(keys())
assert t.lines == ['say("bye")', 'say("other")'], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 8
# %% [task] Empty the argument list
# Write `keys()` for `connect(host, port, timeout)` with the cursor at column 1. Remove everything between the
# brackets, so that the line is `connect()`, in at most 6 keys. The cursor starts **before** the brackets.
# %% [starter]
def keys():
    return ""
# %% [hint]
# `f(` moves onto the bracket. Then `di(` deletes inside the pair.
# %% [solution]
def keys():
    return "f(di("
# %% [check]
import nexus_lab
t = nexus_lab.nvim("connect(host, port, timeout)\nconnect(other)\n")
t.keys(keys())
assert t.lines == ["connect()", "connect(other)"], f"Got {t.lines}"
assert nexus_lab.keycount(keys()) <= 6
