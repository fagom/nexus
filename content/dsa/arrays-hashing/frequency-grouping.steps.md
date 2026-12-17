## 1
### The same letters, shuffled

A librarian in Thrissur is handed a sack of word tiles from a children's game and asked to do something particular with them: **put together all the words that are made of exactly the same letters.**

```
eat   tea   tan   ate   nat   bat
```

`eat`, `tea` and `ate` belong together. `tan` and `nat` belong together. `bat` is on its own. Words like these are called **anagrams**, and the problem, *Group Anagrams*, is an interview classic.

```
input    ["eat", "tea", "tan", "ate", "nat", "bat"]
output   [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
```

### The first idea

Compare each word with the others. Take `eat`: is `tea` an anagram of it? Is `tan`? Is `ate`?

It works, and you can already feel the cost. **Every word against every other word is O(n²) comparisons**, and each comparison is itself some work. For a dictionary of a lakh words, that is five billion anagram checks.

### A different question

The previous lesson had a move for this: when the inner loop is a search, ask what you could look up instead. But there is a snag. **In Two Sum, the partner was an exact value we could compute.** Here, the partner of `eat` could be `tea` or `ate` or `eta`. We can't look up all of them.

So turn the question round. Instead of asking *"is word A like word B?"*, ask:

> **Is there something I can compute from a word alone, which comes out identical for all of its anagrams?**

If there is, the problem dissolves. Words with the same result go in the same pile, and no word is ever compared with another.

### A signature

There is, and you use it without thinking when you solve a jumble in the newspaper. **Put the letters in alphabetical order.**

```
eat  ──sort letters──▶  aet
tea  ──sort letters──▶  aet     same
ate  ──sort letters──▶  aet     same

tan  ──sort letters──▶  ant
nat  ──sort letters──▶  ant     same

bat  ──sort letters──▶  abt     different from all of them
```

`aet` is the word's **signature.** The general term is a **canonical key**: one standard form that all equivalent items map to.

It has to satisfy two conditions, and both are worth saying:

1. **Anagrams get the same key.** Otherwise they end up in different piles
2. **Non-anagrams get different keys.** Otherwise strangers end up in one pile

Sorted letters satisfy both. Compare some keys that would **not**:

```
key = length of the word    eat → 3,  bat → 3     breaks rule 2
key = first letter          eat → e,  tea → t     breaks rule 1
key = set of letters        aab → {a,b}, abb → {a,b}   breaks rule 2
```

The last is subtle and catches people. **How many of each letter matters**, and a set throws that away.

### Then it is a hash map

Once there is a key, grouping is just a dict **from key to the list of words that have it.** It is a set of labelled trays on the librarian's desk:

```
   ┌─────────────────┐  ┌────────────┐  ┌───────┐
   │ eat  tea  ate   │  │ tan  nat   │  │ bat   │
   └─────────────────┘  └────────────┘  └───────┘
          "aet"             "ant"         "abt"
```

For each word: compute its key, walk to the tray with that label and drop it in. If there is no such tray yet, make one.

### In code

Python has a dict that makes the tray for you, `defaultdict`:

```python
from collections import defaultdict

def group_anagrams(words):
    groups = defaultdict(list)
    for w in words:
        key = "".join(sorted(w))   # "tea" -> "aet"
        groups[key].append(w)
    return list(groups.values())
```

Two details. `sorted("tea")` returns a list of characters, `['a', 'e', 't']`, so `"".join` puts it back into a string. **A list can't be a dict key in Python, because it can change. A string can.** And `defaultdict(list)` gives a new empty list the first time a key is touched, which saves you an `if`.

### The cost

With n words, each of length up to L:

```
for each of n words:
   sort its letters       L log L
   look up the key        L          (hashing a string reads it)

total   O(n · L log L)
```

For a lakh words of eight letters, that is a few million operations, in place of five billion comparisons.

### Reading the picture

Two things are drawn: **the six words in a row, and below them a map titled signature → words, which is empty.** Before going on, predict how many rows the map will have at the end, and what their keys will be. Then predict which row will be created last.

### What an interviewer will push on

*"How would you group anagrams?"* "I need a key that's identical for anagrams and different otherwise. Sorting the letters gives one. Then I make a hash map from key to list and do one pass. That's O(n · L log L) for n words of length L, compared with O(n² · L) for pairwise comparison."

*"Why not use a set of the letters as the key?"* "A set loses multiplicity. 'aab' and 'abb' would collide, and they aren't anagrams."

> **New words**
> - **Anagram:** a word formed by rearranging the letters of another.
> - **Canonical key (signature):** a standard form computed from an item, identical for all items that should be treated as the same.
> - **`defaultdict`:** a Python dict that creates a default value the first time a missing key is accessed.

### Check yourself

**1. What are the signatures of `listen` and `silent`?**
Both are `eilnst`.

**2. Someone proposes using the sum of the letters' character codes as the key. What is wrong?**
Different letters can have the same sum, such as `ad` and `bc`, so words that are not anagrams would be grouped together.

## 2
### The first tile

The librarian picks the first tile out of the sack. **It says `eat`.** The desk is completely empty. No trays at all.

Three things happen, and they will happen identically for all six words: **compute the signature, find the tray with that label and drop the word in.** This step does each of them slowly.

### The state before

```
words    [ eat   tea   tan   ate   nat   bat ]
            ▲

groups   { }
```

### 1. Compute the signature

Sort the letters of the word alphabetically. Done by hand:

```
letters as written     e   a   t
in alphabetical order  a   e   t       →  "aet"
```

In Python, this is two operations, and it is worth seeing them separately once:

```python
>>> sorted("eat")
['a', 'e', 't']
>>> "".join(sorted("eat"))
'aet'
```

`sorted` accepts a string and returns **a list of its characters, in order.** `"".join` glues a list of strings together with nothing between them.

### Why glue it back?

Try using the list directly as the key, and Python refuses:

```python
>>> groups = {}
>>> groups[['a', 'e', 't']] = []
TypeError: unhashable type: 'list'
```

This is worth understanding, because you will hit it. **A hash map decides where to store a key by computing a number from its contents.** If the contents could change afterwards, the number would change and the map would look in the wrong place forever after. So Python only allows keys that can't change.

| Type | Can it change? | Usable as a dict key? |
|---|---|---|
| `str` | No | **Yes** |
| `int` | No | **Yes** |
| `tuple` of those | No | **Yes** |
| `list` | Yes | No |
| `set` | Yes | No. `frozenset` is |
| `dict` | Yes | No |

So the signature can be the string `'aet'` or the tuple `('a', 'e', 't')`. Either works. The list doesn't.

### 2. Find the tray

```
is there a key "aet" in groups?
groups = { }      →  no
```

There isn't, so one has to be created, holding an empty list. Written out by hand:

```python
if key not in groups:
    groups[key] = []
groups[key].append(word)
```

That `if` appears in every grouping problem ever written, which is why the standard library removed it. **A `defaultdict(list)` calls `list()`, giving `[]`, the first time a missing key is used:**

```python
from collections import defaultdict

groups = defaultdict(list)
groups["aet"].append("eat")   # no KeyError, no if
```

### 3. Drop the word in

```
groups   { "aet": ["eat"] }
```

**Note what goes into the list: the original word, `eat`, and not the signature.** The signature is only the label on the tray. The output has to contain the actual words. Swapping these two is an easy slip, and it produces `[["aet", "aet", "aet"], ...]`.

### The state after

```
words    [ eat   tea   tan   ate   nat   bat ]
            ▲

groups   ┌────────┐
         │ eat    │
         └────────┘
           "aet"
```

One word read, one tray created.

### The invariant

As with Two Sum, there is a sentence that stays true every time round the loop:

> **After processing the first k words, every one of them is in exactly one group, the group for its own signature.**

It's true now, for k = 1. Each step will keep it true, by putting one more word in the right place. And when k reaches 6, the sentence *is* the answer to the problem. That is a good way to convince yourself, or an interviewer, that a loop is correct.

### What a signature costs

For a word of length L, sorting is O(L log L). For `eat`, L is 3 and it is nothing. **Keep the two sizes separate in your head: n is how many words there are, and L is how long a word is.** A bound like O(n · L log L) only makes sense once both are named. Step 7 will make the L log L part cheaper.

### Reading the picture

The pointer `w` is on the first word, `eat`, which is highlighted. **The map has gained its first row, also highlighted: the key `aet`, with a list containing one word.** The next word is `tea`. Before continuing, say whether the map will have one row or two after it, and why.

### What an interviewer will push on

*"Why can't you use a list as the key?"* "Dict keys have to be hashable, which in practice means immutable. If a key changed after insertion its hash would change and the map couldn't find it. I'd use a string or a tuple."

*"What does `defaultdict` do?"* "It takes a factory function and calls it to create the value the first time a missing key is accessed. With `list`, I can append to a group without checking whether it exists."

> **New words**
> - **Hashable:** usable as a dict key or set member, which requires that the value's hash never changes.
> - **Immutable:** unable to be modified after creation, like a string or a tuple.

### Check yourself

**1. What is `"".join(sorted("banana"))`?**
`"aaabnn"`.

**2. After running `g = defaultdict(list); g["x"].append(1); g["x"].append(2)`, what is `g["x"]`?**
`[1, 2]`. The first access created an empty list and both appends went into it.

## 3
### A second word for the same tray

The librarian reaches into the sack again and draws out **`tea`.** They sort the letters in their head. *a, e, t.* And they look at the desk, where a tray labelled `aet` is already waiting.

**No comparison with `eat` took place.** They never held the two words next to each other. This step is the moment where the idea pays off, so it is worth looking at closely.

### The state before

```
words    [ eat   tea   tan   ate   nat   bat ]
                  ▲

groups   { "aet": ["eat"] }
```

### The three actions

```
1. signature     sorted("tea")  →  "aet"
2. find tray     "aet" in groups?  →  YES
3. drop in       groups["aet"].append("tea")
```

State after:

```
groups   ┌────────────┐
         │ eat   tea  │
         └────────────┘
             "aet"
```

**Still one tray. It has two words in it.**

### What just happened

Compare how the two approaches learn that `eat` and `tea` belong together.

```
PAIRWISE
  take tea. compare it with eat.
  compare it with every other word too.
  work grows with how many words there ARE

WITH A SIGNATURE
  take tea. compute "aet". look up "aet".
  work depends only on tea itself
```

That is the deep difference. **In the second approach, the cost of placing a word does not depend on how many words came before it.** Whether there are five words on the desk or five lakh, `tea` costs one small sort and one lookup.

It is how a post office works. Nobody sorts mail by comparing each letter with all the other letters to see which are going to the same town. They read the pin code.

### The idea has a name in mathematics

*Being an anagram of* is what is called an **equivalence relation**: every word is an anagram of itself, if A is one of B then B is one of A and if A goes with B and B goes with C, then A goes with C.

You don't need the term in an interview. **You do want the instinct it gives you: whenever items fall into groups of "these count as the same", look for a canonical key.** A few problems that are secretly this one:

| Problem | "The same" means | Canonical key |
|---|---|---|
| Group anagrams | Same letters | Sorted letters |
| Duplicate emails | Same address, ignoring case | `email.lower()` |
| Phone numbers in a contact list | Same number, different formatting | **Digits only, last 10** |
| Points on the same vertical line | Same x coordinate | `x` |
| Shifted strings: `abc`, `bcd` | Same gaps between letters | **Tuple of differences** |
| Isomorphic strings: `egg`, `add` | Same repetition pattern | First-seen numbering: `0,1,1` |

The third one you have met in real life. `+91 98470 12345`, `098470-12345` and `9847012345` are one person:

```python
def phone_key(s):
    digits = "".join(c for c in s if c.isdigit())
    return digits[-10:]

phone_key("+91 98470 12345")   # '9847012345'
phone_key("098470-12345")      # '9847012345'
```

Same structure as anagrams. Only the key function changed.

### So write it once

That observation can be turned into code. **The grouping loop doesn't care what the key is:**

```python
def group_by(items, key):
    groups = defaultdict(list)
    for item in items:
        groups[key(item)].append(item)
    return list(groups.values())

group_by(words, lambda w: "".join(sorted(w)))
group_by(emails, str.lower)
group_by(contacts, phone_key)
```

In an interview, this is a good thing to notice aloud: *the loop is standard, and the whole problem is choosing the key.*

### Where keys go wrong

Since everything depends on the key, this is where the bugs are. Two kinds:

**The key is too fine**: items that belong together get different keys. If you forget to lowercase, `Eat` and `tea` sort to `Eat` → `Eat` and `aet`, and land apart, because capital letters sort before small ones.

**The key is too coarse**: items that don't belong together share a key. If you join numbers without a separator, the pair (1, 23) and the pair (12, 3) both become `"123"`.

```python
key = f"{a}{b}"      # ✗  (1, 23) and (12, 3) collide
key = f"{a},{b}"     # ✓
key = (a, b)         # ✓  better: just use a tuple
```

To test a key, **try to think of two items that should be apart and would get the same key, and two that should be together and wouldn't.** Ten seconds, and it catches most of them.

### Reading the picture

The pointer has moved to `tea`, at position 1. **The map still has a single row, `aet`, and that row's list now reads eat, tea.** The next word is `tan`. Compute its signature yourself and say what will be different about what happens to the map.

### What an interviewer will push on

*"What's the general technique here?"* "Canonicalisation. I map each item to a key that's identical exactly when two items should be grouped, then bucket by that key in a hash map. It turns a pairwise problem into a single pass."

> **New words**
> - **Canonicalisation:** converting data that can be written several ways into one standard form.
> - **Key function:** a function that computes the grouping key for an item.

### Check yourself

**1. You want to group file names that differ only in capitalisation and surrounding spaces. What is the key?**
`name.strip().lower()`.

**2. Why is `f"{row}{col}"` a risky key for a grid cell?**
Different cells can produce the same string: row 1, column 12 and row 11, column 2 both give `"112"`. A tuple `(row, col)` avoids it.

## 4
### A word that doesn't fit

Third tile out of the sack: **`tan`.** The librarian sorts its letters. *a, n, t.* They look along the desk for a tray labelled `ant`.

**There isn't one.** There is `aet`, which is close, and close counts for nothing. So they take a new tray, write `ant` on it and put the word inside.

### The state before

```
words    [ eat   tea   tan   ate   nat   bat ]
                        ▲

groups   { "aet": ["eat", "tea"] }
```

### The three actions

```
1. signature     sorted("tan")  →  "ant"
2. find tray     "ant" in groups?  →  no.  create []
3. drop in       groups["ant"].append("tan")
```

State after:

```
groups   ┌────────────┐   ┌───────┐
         │ eat   tea  │   │ tan   │
         └────────────┘   └───────┘
             "aet"          "ant"
```

Two trays. **A new group costs exactly the same as joining an existing one**, and the code is the same line in both cases.

### How different is different?

`tan` and `tea` share two of their three letters. `aet` and `ant` share two characters of their keys. **The hash map is completely indifferent to that.** To it, keys are either equal or not. There is no "nearly".

That is worth being clear about, because it marks the edge of the technique:

```
"group words with the same letters"              ✓ canonical key
"group words that differ by at most one letter"  ✗ no single key
```

The second sounds similar and isn't. `cat` is one letter from `bat`, and `bat` is one letter from `bad`, but `cat` is two letters from `bad`. **"Differs by at most one" doesn't divide words into clean groups**, so there is no label you could write on a tray. When similarity is approximate, you need something else. When it is exact equality of some derived form, a key works.

### Order of the output

A practical question that comes up when you run your code and compare it with the expected answer. **In what order do the groups come out?**

In modern Python, a dict remembers **the order in which keys were first inserted.** So `aet` will come before `ant`, because `eat` came before `tan`. And within a tray, words are in the order they were appended.

```
list(groups.values())
→ [["eat", "tea", ...], ["tan", ...], ...]
     first key created   second key created
```

The problem usually says *any order is accepted.* If a test demands a particular order, sort explicitly at the end, and don't rely on the map. In many other languages, a hash map's iteration order is unspecified.

### When you only need the count

While there are two trays on the desk, here is the sibling of this technique, which is at least as common in interviews. Suppose the question were **how many words have each signature?** You don't need the words at all. **Store a number instead of a list:**

```python
from collections import Counter

counts = Counter("".join(sorted(w)) for w in words)
# Counter({'aet': 3, 'ant': 2, 'abt': 1})
```

`Counter` is a dict from key to how many times it appeared. This is a **frequency table**, the other half of this lesson's title, and it answers a whole family of questions:

```python
c = Counter("mississippi")
# {'i': 4, 's': 4, 'p': 2, 'm': 1}

c["s"]                    # 4   how many s?
c["z"]                    # 0   missing keys count as 0
c.most_common(2)          # [('i', 4), ('s', 4)]   top k
[k for k, v in c.items() if v == 1]   # ['m']   unique ones
Counter("listen") == Counter("silent")  # True   anagrams?
```

Choose between them by what the answer needs:

| The question | Value to store | Tool |
|---|---|---|
| Which items are in each group? | A list of items | `defaultdict(list)` |
| How many are in each group? | A count | **`Counter`** |
| Has this group been seen at all? | Nothing | `set` |
| Where did it first appear? | An index | `dict` |

**Store the least that answers the question.** A list of a million words is a lot of memory to keep if all you will ever read is its length.

### Memory, for this problem

Since we do need the words: the map holds every word once, in some tray, plus one key per tray. **That's O(n · L) space**, about the size of the input. In the worst case no two words are anagrams and there are n trays of one word each, which is the same bound.

### Reading the picture

The pointer is on `tan`, at position 2. **The map now has two rows: `aet` with two words, and a new highlighted row, `ant`, with one.** Three words remain: `ate`, `nat`, `bat`. For each, say which row it will go into or whether it will make a new one. You can finish the entire problem from here, in your head.

### What an interviewer will push on

*"What if I only wanted the size of the largest group?"* "Then I wouldn't store the words. I'd use a Counter keyed by signature and take the maximum count, which keeps only a key and an integer per group."

*"What if words should be grouped when they differ by one letter?"* "Then a canonical key doesn't exist, because that relation isn't transitive. It becomes a graph problem, connecting words that are one edit apart and finding components."

> **New words**
> - **Frequency table:** a map from each distinct value to the number of times it occurs.
> - **`Counter`:** Python's dict subclass for frequency tables.

### Check yourself

**1. What does `Counter("banana").most_common(1)` return?**
`[('a', 3)]`.

**2. You need to report whether any two words in a list are anagrams of each other. What is the smallest thing you can store?**
A set of signatures. For each word, compute its signature and return True if it is already in the set.

## 5
### Three in one tray

Fourth tile: **`ate`.** *a, e, t.* The librarian doesn't even have to search for long. That tray has been sitting at the left of the desk since the very first word.

The mechanics are now familiar, so this step runs them in three lines and then spends its time on something more valuable: **the problems that are built on top of a frequency table**, since that is what interviews actually ask.

### The state

```
BEFORE   { "aet": ["eat", "tea"],         "ant": ["tan"] }

         signature of "ate" → "aet"
         "aet" exists → append

AFTER    { "aet": ["eat", "tea", "ate"],  "ant": ["tan"] }
```

```
┌──────────────────┐   ┌───────┐
│ eat   tea   ate  │   │ tan   │
└──────────────────┘   └───────┘
        "aet"            "ant"
```

`eat`, `tea` and `ate` are together, and **at no point were any two of them compared.**

### Question 1: which group is biggest?

Once things are grouped, the size of each group is free:

```python
largest = max(groups.values(), key=len)
# ['eat', 'tea', 'ate']
```

One pass to build, one pass over the groups. O(n) on top of the signatures.

### Question 2: the k most frequent

*"Return the two most common words in this list of searches."* Count first, then pick the top:

```python
from collections import Counter

def top_k(items, k):
    return [x for x, _ in Counter(items).most_common(k)]

top_k(["dosa", "idli", "dosa", "vada", "dosa", "idli"], 2)
# ['dosa', 'idli']
```

How `most_common` gets them matters for the complexity. With m distinct values, **sorting them all is O(m log m), and keeping only the best k in a heap is O(m log k).**

There is an even neater answer, which interviewers enjoy. **No value can appear more than n times.** So make one bucket per possible count, and put each value in the bucket for its count:

```
items: dosa ×3,  idli ×2,  vada ×1        n = 6

bucket   0   1       2       3     4   5   6
         ·  [vada]  [idli]  [dosa]  ·   ·   ·

read from the right until you have k values  →  dosa, idli
```

```python
def top_k_linear(items, k):
    buckets = [[] for _ in range(len(items) + 1)]
    for x, c in Counter(items).items():
        buckets[c].append(x)
    out = []
    for c in range(len(items), 0, -1):
        out.extend(buckets[c])
        if len(out) >= k:
            break
    return out[:k]
```

**O(n), with no sorting at all.** It is the counting sort idea: use the count itself as an index.

### Question 3: the first one that is unique

*"Find the first character in the string that appears exactly once."* You can't know a character is unique until you have seen the whole string, **so it takes two passes: one to count and one to check, in order.**

```python
def first_unique(s):
    c = Counter(s)
    for i, ch in enumerate(s):
        if c[ch] == 1:
            return i
    return -1

first_unique("malayalam")   # 4   the 'y'
```

```
m a l a y a l a m
counts:  m2  a4  l2  y1
walk:    m no, a no, l no, a no, y YES → index 4
```

Two passes is still O(n). **Don't contort a solution to avoid a second pass**: 2n and n are the same complexity.

### Question 4: can this be made from that?

*"Can the ransom note be assembled from letters cut out of this magazine? Each letter can be used once."* It is a question of **supply and demand**, per letter:

```python
def can_build(note, magazine):
    have = Counter(magazine)
    for ch in note:
        if have[ch] == 0:
            return False
        have[ch] -= 1          # use one up
    return True

can_build("aab", "baa")   # True
can_build("aab", "ab")    # False   only one 'a'
```

The same shape answers *is there enough stock for this order?* and *do these tiles spell this word?*

### The family resemblance

All four, and Group Anagrams, have the same skeleton:

```
1. decide what counts as "the same"       → the key
2. one pass to build  key → count or list
3. read the answer off the map
```

So when a problem says *how many times, most common, duplicates, unique, same letters, enough of*, **try writing down the frequency table for the sample input by hand before thinking about code.** Very often the solution is visible as soon as the table is.

### A limit worth knowing

The table holds one entry per **distinct** value. For lowercase letters that is at most 26, so it is effectively O(1) space however long the string is. **For user ids in a day of traffic, it could be a hundred million entries**, and then you would partition the data or use an approximate structure. Saying *"O(m) space, where m is the number of distinct values"* is more precise than O(n), and interviewers notice.

### Reading the picture

The pointer is on `ate`, at position 3. **The `aet` row is highlighted and its list has grown to three words.** The `ant` row is untouched. Two words remain. Predict the final length of each list in the map, including any row that doesn't exist yet.

### What an interviewer will push on

*"Find the k most frequent elements, faster than O(n log n)."* "Count with a hash map, then bucket the distinct values by count, since a count can't exceed n. Reading buckets from high to low gives the top k in O(n)."

> **New words**
> - **Bucket (by count):** an array slot indexed by frequency, holding the values that occurred that many times.

### Check yourself

**1. What is returned by `first_unique("aabbc")`?**
4, the index of `c`, the only character that occurs once.

**2. Why does the bucket approach to top-k need an array of length n + 1?**
A value can occur up to n times, so the valid counts are 0 to n, which is n + 1 possible indexes.

## 6
### The fifth tile

**`nat`.** *a, n, t.* There is a tray for that: it was made for `tan` two draws ago and has been waiting with one word in it.

Then the sack has one tile left, **`bat`.** *a, b, t.* No such tray. A third one is made. **And the problem is finished.**

### The last two, together

```
word   signature   tray exists?   groups after
────   ─────────   ────────────   ──────────────────────────────────────
nat      ant           yes        aet: eat tea ate │ ant: tan nat
bat      abt           no         aet: eat tea ate │ ant: tan nat │ abt: bat
```

```
┌──────────────────┐   ┌────────────┐   ┌───────┐
│ eat   tea   ate  │   │ tan   nat  │   │ bat   │
└──────────────────┘   └────────────┘   └───────┘
        "aet"               "ant"         "abt"
```

Read off the values, without the labels, and that is the answer:

```
[["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
```

### The full trace

Here is the whole run on one screen. This is the table you would draw if asked to walk through your code:

```
 k │ word │ key │ action        │ trays
───┼──────┼─────┼───────────────┼──────
 1 │ eat  │ aet │ new tray      │   1
 2 │ tea  │ aet │ join aet      │   1
 3 │ tan  │ ant │ new tray      │   2
 4 │ ate  │ aet │ join aet      │   2
 5 │ nat  │ ant │ join ant      │   2
 6 │ bat  │ abt │ new tray      │   3
```

Six words, six signatures, six lookups. **Pairwise comparison would have needed up to 15 anagram checks**, which doesn't sound like much worse. Scale it:

```
words        signatures     pairwise checks
      6              6                  15
  1,000          1,000             499,500
100,000        100,000       4,999,950,000
```

### Test the edges

Before calling it done, run the awkward inputs in your head. There are four worth trying here, and each takes a few seconds:

```python
group_anagrams([])
# []                 loop never runs

group_anagrams([""])
# [[""]]             key is "", a perfectly good key

group_anagrams(["a"])
# [["a"]]            one word, one tray

group_anagrams(["ab", "ba", "ab"])
# [["ab", "ba", "ab"]]   duplicates are kept
```

The last one is worth a glance. **The same word twice appears twice in the output**, because we append words and never de-duplicate them. That is almost certainly what is wanted, and it would not be what you got if you had stored each tray as a set.

### Questions to ask first

And there are assumptions hiding in the problem that an interviewer will be pleased to be asked about, before you write anything:

| Question | If the answer is | The change |
|---|---|---|
| Are `Eat` and `tea` anagrams? | Yes | Lowercase before computing the key |
| Do spaces count, as in `dormitory` and `dirty room`? | No | Remove spaces in the key function |
| Only a to z, or any Unicode? | **Any** | Sorted-string key still works. A 26-slot count array doesn't |
| How long can a word be? | Very long | A count-based key beats sorting. Next step |

Notice that **every one of these changes only the key function.** The loop never changes. That is a good property of the design to point out.

### Where the time goes

It is worth being able to break down the cost line by line, because "O(n · L log L)" is easier to defend when you know which part is which:

```python
for w in words:                     # n times
    key = "".join(sorted(w))        #   L log L  ◀── the dominant term
    groups[key].append(w)           #   L to hash the key, O(1) to append
return list(groups.values())        # O(number of groups), once
```

One subtle point in there. **We often say a hash lookup is O(1), and with a string key it is really O(L)**, because computing the hash means reading the string. It doesn't change the total here, since sorting already costs more, but it matters for the comparison in the next step.

### Reading the picture

The pointer is on `nat`, at position 4, **and the `ant` row is highlighted, now holding tan and nat.** The `aet` row still has its three words. One word remains. Draw the final state of the map on paper, all three rows. If it matches the trays above, you have run the whole algorithm yourself.

### What an interviewer will push on

*"Test your solution."* Name the cases before running them: empty input, an empty string, a single word, duplicates and a case with no anagrams at all. Then state what each should return. It takes under a minute and it is a strong signal.

*"What's the complexity?"* "O(n · L log L) time, for n words of maximum length L, dominated by sorting each word. O(n · L) space for the keys and the grouped words."

> **New words**
> - **Dominant term:** the part of a running time that grows fastest and so determines the overall complexity.

### Check yourself

**1. How many groups does `group_anagrams(["abc", "cab", "xyz", "zyx", "q"])` produce?**
Three: the keys are `abc`, `xyz` and `q`.

**2. An interviewer says `"Listen"` and `"Silent"` should be grouped. What one line changes?**
The key: `"".join(sorted(w.lower()))`. The loop stays the same, and the original words are still what gets stored.

## 7
### "Can you avoid the sort?"

You've presented the solution. It works, you have traced it and you have given the complexity. And the interviewer says: **"You're sorting every word. Do you have to?"**

This is a classic follow-up, and the answer teaches something that applies well beyond anagrams. So let's ask what the sort was for.

### What did sorting give us?

Look at `aet`. What information is in it? **That the word has one a, one e and one t.** Sorting was just a way of writing that information down in a standard order.

But there is a more direct way to find out how many of each letter a word has. **Count them.** One pass over the word, with 26 counters:

```
word: "eat"

          a  b  c  d  e  f  g  ...  s  t  u  ...  z
start   [ 0, 0, 0, 0, 0, 0, 0, ... 0, 0, 0, ... 0 ]
see e   [ 0, 0, 0, 0, 1, 0, 0, ... 0, 0, 0, ... 0 ]
see a   [ 1, 0, 0, 0, 1, 0, 0, ... 0, 0, 0, ... 0 ]
see t   [ 1, 0, 0, 0, 1, 0, 0, ... 0, 1, 0, ... 0 ]
```

Now do `tea` and `ate` in your head. **The same array comes out**, because the order in which you tally doesn't affect the tallies. It is a valid signature.

### In code

The one new trick is turning a letter into an index from 0 to 25. `ord` gives a character's numeric code, so subtracting the code of `a` does it:

```python
ord('a')            # 97
ord('e')            # 101
ord('e') - ord('a') # 4     'e' is slot 4
```

```python
def letter_key(word):
    counts = [0] * 26
    for ch in word:
        counts[ord(ch) - ord('a')] += 1
    return tuple(counts)      # tuple: hashable

def group_anagrams(words):
    groups = defaultdict(list)
    for w in words:
        groups[letter_key(w)].append(w)
    return list(groups.values())
```

`tuple(counts)` is there for the reason from step 2: **a list can't be a dict key.**

### Compare the two keys

```
                    sorted string     count tuple
work per word         O(L log L)        O(L + 26)
size of the key         L chars         26 numbers
"eat"                   "aet"           (1,0,0,0,1,0,...,1,...)
works for any
characters?              yes            no. a–z only
lines of code             1               5
```

So counting is **asymptotically better: O(L) in place of O(L log L).** The price is the one in the step's text: a bigger key. For a three-letter word, we have replaced a 3-character key with 26 numbers.

### Which is faster, really?

Now the part that separates a good answer from a recited one. **Better Big-O doesn't automatically mean faster on your data.**

```
L = 5   (typical English word)
   sorted:  5 × ~2.3   ≈  12 steps, and done in C by Python
   counts:  5 + 26     ≈  31 steps, in a Python loop
   → sorting wins

L = 10,000   (DNA fragments, say)
   sorted:  10,000 × 13  ≈  130,000 steps
   counts:  10,000 + 26  ≈   10,000 steps
   → counting wins, by a lot
```

The `+ 26` is a fixed cost per word. **It is negligible when words are long and it dominates when they are short.** So the honest answer to the interviewer is:

> "For short words I'd keep the sort. It's simpler and probably faster. If the words are long, a 26-count tuple makes the key O(L)."

That answer shows you know the asymptotics *and* know what they leave out.

### A middle option

If the alphabet is large or unknown, but words are long, you can count with a dict and only pay for the characters that actually appear:

```python
def key_any(word):
    return frozenset(Counter(word).items())

key_any("eat")
# frozenset({('e', 1), ('a', 1), ('t', 1)})
```

A `frozenset` is a set that can't change, so it is hashable, and it doesn't care about order. **It works for Malayalam or emoji as well as for a to z.**

### A clever key that is a trap

You may see this one suggested online: give each letter a prime number and multiply them. a = 2, b = 3, c = 5 and so on. Since prime factorisation is unique, anagrams give the same product.

It is true and pretty. **It also produces enormous numbers for long words, which overflow in Java or C++ and silently create false matches.** It is worth recognising, and worth not using.

### The lesson on one card

```
"Are these the same, in some sense?"   →  find a canonical key
"Group them"                           →  key → list
"How many of each?"                    →  key → count  (Counter)
"Top k"                                →  count, then bucket or heap
"Key must be hashable"                 →  str, tuple, frozenset
```

### The whole answer, in one minute

> "Anagrams are words with the same letter counts, so I'll compute a canonical key per word and group by it in a hash map. The simplest key is the word's letters sorted, which gives O(n · L log L). If words are long and lowercase, I can use a tuple of 26 counts instead, which makes the key O(L). Either way it's one pass, with no pairwise comparisons, and O(n · L) space. I'd check whether case and spaces matter, since that only changes the key function."

### Reading the picture

Two maps are drawn. **On the left, the counts for `eat`: e 1, a 1, t 1. That is the second kind of key, for one word.** On the right, the finished result, with its three rows. Write the count key for `tea` and check that it equals the one shown. Then write it for `tan`, and point at the first letter where it differs.

### What an interviewer will push on

*"Can you do better than sorting each word?"* "Yes: count the letters into a 26-slot array and use it as a tuple key, which is O(L) per word. It has a fixed cost of 26 per word, so it pays off for long words and may not for short ones, and it assumes a known small alphabet."

> **New words**
> - **`ord`:** the Python function returning the numeric code of a character.
> - **`frozenset`:** an immutable set, which can be used as a dict key.

### Check yourself

**1. What is `ord('d') - ord('a')`, and what does it represent?**
3. It is the slot for `d` in a 26-element count array.

**2. Two words have count keys `(2, 1, 0, …)` and `(1, 2, 0, …)`. Are they anagrams?**
No. The first has two a's and one b, and the second has one a and two b's.

**3. When would you prefer the sorted-string key even though the count key has better complexity?**
When words are short, where sorting a few characters is cheaper than building a 26-element key, or when the input may contain characters outside a to z.
