# %% [lab] 25 | Containers that fit the job
# %%
from collections import Counter, defaultdict, deque

words = "to be or not to be".split()
Counter(words).most_common(2)
# %%
by_length = defaultdict(list)
for w in words:
    by_length[len(w)].append(w)
dict(by_length)
# %%
window = deque(maxlen=3)
for n in range(6):
    window.append(n)
list(window)
# %% [task] Group anagrams
# Write `group_anagrams(words)` returning a list of groups, each a list of words that are anagrams of
# each other. Keep words in input order, and groups in order of first appearance.
# %% [starter]
def group_anagrams(words):
    return []
# %% [hint]
# The sorted letters make a key: `"".join(sorted(word))`.
# %% [solution]
def group_anagrams(words):
    groups = defaultdict(list)
    for w in words:
        groups["".join(sorted(w))].append(w)
    return list(groups.values())
# %% [check]
assert group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]) == [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
assert group_anagrams([]) == []
