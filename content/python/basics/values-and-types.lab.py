# %% [lab] 20 | Names, objects and mutability
# Run each cell, and predict the output before you do.
# %%
x = [1, 2]
y = x
y.append(3)
x, x is y
# %%
a = "nexus"
b = a.upper()
a, b, type(a).__name__
# %%
0.1 + 0.2 == 0.3, round(0.1 + 0.2, 2) == 0.3, 2**100
# %% [task] Do not mutate the caller's list
# Write `with_item(items, item)` returning a **new** list with `item` added. The original must not change.
# %% [starter]
def with_item(items, item):
    items.append(item)
    return items
# %% [hint]
# `[*items, item]` builds a new list.
# %% [solution]
def with_item(items, item):
    return [*items, item]
# %% [check]
original = [1, 2]
result = with_item(original, 3)
assert result == [1, 2, 3], "Return the list with the item added"
assert original == [1, 2], "The caller's list changed"
# %% [task] Fix the shared default
# `add_tag` leaks tags between calls. Make each call start from an empty list unless one is passed.
# %% [starter]
def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags
# %% [solution]
def add_tag(tag, tags=None):
    tags = [] if tags is None else tags
    tags.append(tag)
    return tags
# %% [check]
assert add_tag("a") == ["a"] and add_tag("b") == ["b"], "Separate calls must not share a list"
mine = ["x"]
assert add_tag("y", mine) == ["x", "y"], "A list that is passed in should be used"
