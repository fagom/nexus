# %% [lab] 40 | Build the completion prompt
# %%
repo = {"billing.py": "def total(items):\n    return sum(i.price for i in items)\n",
        "tax.py": "def add_tax(amount, rate):\n    return amount * (1 + rate)\n",
        "readme.md": "A shop."}
current = "from billing import total\n\ndef invoice(items):\n    subtotal = total(items)\n    return add_tax("
print(current)
# %% [task] Retrieve context within a budget
# Write `context(repo, prefix, budget)`: pick files that **define** a name used in the prefix
# (`def name(`), in order of how close to the cursor the name appears (nearest first), while their total
# length stays within `budget` characters. Return the list of file names.
# %% [starter]
def context(repo, prefix, budget=500):
    return list(repo)
# %% [solution]
import re

def context(repo, prefix, budget=500):
    hits = []
    for name, text in repo.items():
        where = [prefix.rfind(f + "(") for f in re.findall(r"def (\w+)\(", text)]
        if where and max(where) >= 0:
            hits.append((max(where), name))
    out, used = [], 0
    for _, name in sorted(hits, reverse=True):
        if used + len(repo[name]) <= budget:
            out.append(name)
            used += len(repo[name])
    return out
# %% [check]
assert context(repo, current) == ["tax.py", "billing.py"], context(repo, current)
assert context(repo, current, 65) == ["tax.py"], "Stay within the budget"
assert context(repo, "x = 1") == []
