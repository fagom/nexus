# %% [task] Harder: snake_case to camelCase
# Write `keys()` that turns every `snake_case` name on the line `get_user_name and set_value` into camelCase
# (`getUserName and setValue`). Return an Ex command ending with `<CR>`, for the current line.
# %% [starter]
def keys():
    return ""
# %% [hint]
# Match an underscore and the letter after it with a group, and use `\u` in the replacement to upper-case the next character.
# %% [solution]
def keys():
    return r":s/_\(\a\)/\u\1/g<CR>"
# %% [check]
import nexus_lab
t = nexus_lab.nvim("get_user_name and set_value\nkeep_this\n")
t.keys(keys())
assert t.lines == ["getUserName and setValue", "keep_this"], f"Got {t.lines}"
