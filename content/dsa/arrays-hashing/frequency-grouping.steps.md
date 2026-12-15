## 1
Anagrams are words made of the same letters, like `eat` and `tea`. Comparing every pair costs O(n²) comparisons. A signature that is identical for all anagrams lets a hash map do the grouping in one pass: the key is the signature, the value is the list of words. Choosing the right key is the whole problem.

## 2
Sorting the letters of `eat` gives `aet`. That key is not in the map yet, so a new list is created holding `eat`. In Python, `defaultdict(list)` removes the “is the key there?” check. The original word goes into the list, not the sorted form, since the output must contain the input words.

## 3
`tea` also sorts to `aet`, so the lookup finds the existing group and appends. No comparison with `eat` was ever made: equality of keys did the work. Hashing the key costs time proportional to its length, so each word costs O(L log L) for the sort plus O(L) for the lookup.

## 4
`tan` sorts to `ant`, a key we have not seen, so it starts a second group. The number of groups is not known in advance, and the map grows as needed. The same idea groups other things: log lines by template, users by city, or files by content hash to find duplicates.

## 5
`ate` sorts to `aet` and joins `eat` and `tea`. The order inside each group follows the input order, which matters if a test compares exact output. If any order is accepted, say so in the interview and do not spend time sorting the result, which would add cost for nothing.

## 6
`nat` sorts to `ant` and joins `tan`. The pass is over: two groups. Total time is O(n · L log L) for n words of length L, and memory is O(n · L) since every word is stored. Returning `list(groups.values())` gives the answer directly from the map.

## 7
Sorting is simple and fast for short words. For long words, count the 26 letters and use the tuple of counts as the key, which is O(L). It assumes a known alphabet; for Unicode text, sorting or a sorted tuple of counter items is safer. Mention the trade-off, then pick the clearer code.
