## 1
### How does your phone finish the word for you?

You type **ca** into a search box and the app instantly offers *car*, *cart* and *cat*. It did not read through every word in the dictionary to find those. It jumped straight to the place where words starting with "ca" live. The structure that makes this possible is called a **trie** (pronounced "try", from the word re*trie*val), also known as a **prefix tree**.

### Why not a list or a hash set?

Suppose you store the words `car`, `cat`, `cart` and `dog`. Two obvious choices:

- **A list of words.** To find all words starting with "ca", scan the whole list and compare. That costs O(n × length) for n words: slow for a dictionary of a hundred thousand words
- **A hash set.** Great for "is *cat* a word?" in O(length), but it **cannot answer prefix questions** at all. A hash of "ca" tells you nothing about "car". To find words starting with "ca" you'd still scan everything

A trie is built to answer **prefix questions fast**: *"Is there any word starting with ca?"*, *"List the words starting with ca"*, *"What's the longest word that starts with this?"*

### The idea: one letter per step

A trie is a tree where **each edge carries one letter**, and a path from the root spells out a prefix. Words that start the same way **share the same path** instead of being stored separately.

The caption: *"Each edge is a letter. Words sharing a prefix share the path. Green nodes mark the end of a word."* Here is what our four words look like once inserted:

```
              •  (root, the empty prefix)
            /   \
           c     d
           │     │
           a     o
          / \    │
         r   t   g*
        / \
       t*  *
```

Reading it: from the root, `c → a → r` spells "car". Then `c → a → t` spells "cat", sharing the first two letters. And `c → a → r → t` spells "cart", continuing past "car". A separate branch `d → o → g` spells "dog". The `*` marks the nodes where a **word ends** (not every node is a word: "ca" is only a prefix, since nobody inserted "ca").

The picture, at this step, shows only the **root**: a single dot labelled `•`. It stands for the empty prefix.

### Why the word-end marker matters

Look at `car` and `cart`. The node for "car" is on the path to "cart", but "car" is *also* a word on its own. We need a flag at each node: **"a word ends here"**. Without it, we couldn't tell whether "car" was inserted or is merely the start of "cart".

### The structure in code

```python
class TrieNode:
    def __init__(self):
        self.children = {}          # letter → TrieNode
        self.is_word = False        # does a word end at this node?

class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word):
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()      # create the missing node
            node = node.children[ch]
        node.is_word = True                         # mark the end

    def search(self, word):                         # is the whole word stored?
        node = self._walk(word)
        return node is not None and node.is_word

    def starts_with(self, prefix):                  # is anything stored with this prefix?
        return self._walk(prefix) is not None

    def _walk(self, s):
        node = self.root
        for ch in s:
            if ch not in node.children:
                return None
            node = node.children[ch]
        return node
```

Three operations, each a **walk down the tree following the letters**. The `children` dictionary maps a letter to the next node. (For lowercase-only input, a fixed list of 26 slots works too; a dictionary handles any alphabet and uses less memory when branching is sparse.)

### The cost

```
insert, search, starts_with:   O(L)    where L is the length of the word/prefix
```

Not O(n), the number of words! The time depends only on **how long the query is**, never on how many words are stored. That is what makes autocomplete fast even on millions of words.

```
space   O(total letters)    at most one node per letter inserted;
                            shared prefixes save space
```

### Reading the diagram

A single node labelled `•`: the **root**, with no edges yet. **The trie is empty.** Before the next step, predict how many new nodes inserting "car" will create, given that there's nothing in the tree yet.

### What an interviewer will push on

*"What is a trie and when would you use it?"* "A tree where each edge is a letter and each path from the root spells a prefix, with a flag on nodes where a word ends. It's for prefix queries such as autocomplete, spell-check and dictionary lookups, where insert, search and prefix lookup each cost O(L), the length of the word, independent of how many words are stored."

*"Why not a hash set?"* "A hash set answers exact membership but can't answer prefix queries without scanning all keys. A trie follows shared prefixes, so a prefix question is a single walk."

> **New words**
> - **Trie (prefix tree):** a tree in which each edge is a letter and paths spell prefixes of the stored words.
> - **Prefix:** the first few letters of a word. "ca" is a prefix of "car".
> - **Root:** the starting node, representing the empty prefix.
> - **Word-end flag:** a mark on a node saying a stored word finishes there.
> - **Autocomplete:** suggesting words that start with what has been typed so far.

### Check yourself

**1. Why does the trie need a word-end flag?**
A node can be both a word (like "car") and part of a longer word (like "cart"), and the flag tells them apart from mere prefixes.

**2. What does the cost of a lookup depend on?**
Only the length of the query, not the number of stored words.

## 2
### Insert "car"

The trie is empty. We walk the letters of **car**, creating a node for each letter that's missing.

```
start at the root
'c': no child 'c'  →  create node "c"  → move to it
'a': no child 'a'  →  create node "ca" → move to it
'r': no child 'r'  →  create node "car" → move to it
mark "car" as a word end
```

The caption: *"Walk letter by letter, creating only the missing nodes."* The picture shows three new nodes in a chain, `c`, `a` and `r`, all tinted active.

```
 •  ──c──▶  c  ──a──▶  a  ──r──▶  r*
```

### What exactly is stored

Each **node** represents a prefix (`c`, `ca`, `car`) and each **edge** carries the letter that extends the prefix. In the picture, the node labels show the letter that leads into the node: the first node says `c`, the second `a`, the third `r`. The path from the root spells the word.

In the code, the nodes are `TrieNode` objects whose `children` dictionaries look like:

```
root.children  = {'c': ─▶ node_c}
node_c.children = {'a': ─▶ node_ca}
node_ca.children = {'r': ─▶ node_car}
node_car.is_word = True
```

### How many nodes were created?

Three, one for each letter, since the trie was empty. In general, inserting a word creates **at most L new nodes**, and fewer if some of its prefix already exists. That's the saving: shared prefixes are stored once.

### The cost of this insert

```
3 letters  →  3 dictionary look-ups and 3 node creations   O(L) = O(3)
```

### Why a node per letter and not per word

Storing a node per **word** (as a hash set does) can't share structure. Storing one node per **prefix** makes each shared prefix a single node. For a dictionary of 100,000 English words with an average length of 8, a trie stores perhaps 250,000 nodes, far fewer than the 800,000 letters, thanks to sharing.

### Trace table

```
 operation     │ walk                      │ nodes created │ marked as word
───────────────┼───────────────────────────┼───────────────┼───────────────
 insert car    │ •→c (new)→a (new)→r (new) │ 3             │ car
```

### Reading the diagram

A chain of three nodes (c, a, r) hangs from the root, all tinted active, joined by arrows. **The chain is the path for "car".** Predict how many new nodes inserting "cat" will create, given that "ca" already exists.

### What an interviewer will push on

*"How many nodes can inserting a word of length L create?"* "At most L: one for each letter not already present. If part of the prefix exists, those letters reuse existing nodes."

*"How is a trie stored in memory?"* "Each node holds a map from letters to child nodes, plus a flag. A dictionary suits large or sparse alphabets, while a fixed array of 26 gives faster indexing for lowercase letters."

> **New words**
> - **Child:** a node reached by following an edge from another node.
> - **Shared prefix:** letters at the start of several words, stored in a single path.

### Check yourself

**1. How many nodes does the first insert create and why?**
Three, one per letter, since the trie was empty.

**2. In the code, what does `node.children[ch]` give?**
The child node reached by following the edge labelled `ch`.

## 3
### Insert "cat"

Now insert **cat**. Walk its letters from the root:

```
'c': child 'c' exists  →  reuse it
'a': child 'a' exists  →  reuse it
't': no child 't' under "ca"  →  create node "cat"
mark "cat" as a word end
```

The caption is the same: *"Walk letter by letter, creating only the missing nodes."* The picture shows `c` and `a` tinted active (the shared path), the new node `t` tinted active, and the node for "car" now tinted **found** (it's a completed word).

```
 •──c──▶ c ──a──▶ a ──r──▶ r*
                    └──t──▶ t*
```

### One new node, two reused

Only the final letter needed a new node. The prefix "ca" is **shared** by "car" and "cat". This sharing is the whole point of the structure:

```
words:     car   cat
letters:   3  +  3  =  6
nodes:     c, a, r, t  =  4     (plus the root)
```

### The branching

The node "ca" now has **two children**: `r` and `t`. A node with several children is a point where words diverge. Each child's subtree holds all words with that longer prefix: everything under `ca → r` begins "car", everything under `ca → t` begins "cat".

### Why the order of insertion doesn't matter

If we'd inserted "cat" first and "car" afterwards, we'd get the very same tree (children are keyed by letter, not by order). A trie is a **canonical** structure for a set of words: the same set always gives the same shape. That's unlike a binary search tree, whose shape depends on insertion order.

### Counting prefix sharing

The saving grows with similar words. Consider the words `internet`, `internal`, `interval`, `interview`: all share the 5-letter prefix "inter". A trie stores that prefix once. This is also why tries compress well for URLs, file paths and IP addresses, which have long shared beginnings.

### Trace table

```
 operation     │ walk                       │ nodes created │ marked as word
───────────────┼────────────────────────────┼───────────────┼───────────────
 insert car    │ •→c (new)→a (new)→r (new)  │ 3             │ car
 insert cat    │ •→c→a→t (new)              │ 1             │ cat
```

### Reading the diagram

The path `c → a` is tinted active as the shared prefix, a new `t` node branches off `a`, and the `r` node (for "car") is tinted found. **Two words now share two nodes.** Predict what inserting "cart" will do: which existing node does it extend, and how many nodes does it create?

### What an interviewer will push on

*"Does insertion order change the trie's shape?"* "No. Children are keyed by letter, so the same set of words always produces the same tree, unlike a binary search tree."

*"Where do tries save space?"* "When many words share prefixes, such as URLs, dictionary words with common stems, or IP addresses, because each shared prefix is stored once."

> **New words**
> - **Canonical structure:** one whose shape is fixed by its contents, not by the order of building.
> - **Branching node:** a node with more than one child.

### Check yourself

**1. How many nodes does inserting "cat" create after "car" is stored?**
One: the node for `t`. The `c` and `a` nodes are reused.

**2. Does inserting "cat" before "car" change the final trie?**
No. The shape depends only on the set of words.

## 4
### Insert "cart"

Now insert **cart**. It extends an existing word.

```
'c': exists  →  reuse
'a': exists  →  reuse
'r': exists  →  reuse            (this node is already marked as the end of "car")
't': no child 't' under "car"  →  create node "cart"
mark "cart" as a word end
```

The picture shows the path c → a → r → t tinted active and the "cat" node tinted found. The new `t` hangs below `r`:

```
 •──c──▶ c ──a──▶ a ──r──▶ r* ──t──▶ t*
                    └──t──▶ t*
```

### A word inside a word

The node for "car" is **both** a complete word and a stepping stone to "cart". That's why we mark the end with a flag on the node instead of "leaves are words". Leaves aren't the only words: in this trie, `r*` has a child and is still a word.

### The reverse order

What if we'd inserted "cart" first and "car" second? "car" would walk three existing nodes and create nothing, only setting `is_word = True` on the node for "car". An insert can create **zero** new nodes: it simply flags an existing prefix as a word. Worth testing:

```python
t = Trie()
t.insert("cart")
t.search("car")      # False: "car" is only a prefix so far
t.insert("car")
t.search("car")      # True: now flagged
```

### What is stored at a word-end node

The flag is a boolean here. Tries often store more at word ends:

| Stored | Use |
|---|---|
| `True` | Plain dictionary |
| A count | How many times the word was inserted (word frequency) |
| The full word | Return it directly when found (saves rebuilding it) |
| A value | A map from strings to values (a "trie map") |
| A priority/score | Top-k autocomplete suggestions |

For autocomplete with ranking ("Design Search Autocomplete System"), each node can keep a small list of the best few suggestions below it, trading memory for speed.

### Deleting a word

Delete by clearing the flag, and prune nodes that no longer lead to any word:

```python
def delete(self, word):
    def _delete(node, i):
        if i == len(word):
            node.is_word = False
        else:
            ch = word[i]
            child = node.children.get(ch)
            if child is None:
                return False
            if _delete(child, i + 1):
                del node.children[ch]
        return not node.is_word and not node.children      # prunable?
    _delete(self.root, 0)
```

Deleting "cart" removes the `t` node (nothing else uses it) but leaves "car", whose node is still a word. Deleting "car" while "cart" exists only clears the flag.

### Trace table

```
 operation     │ walk                       │ nodes created │ marked as word
───────────────┼────────────────────────────┼───────────────┼───────────────
 insert car    │ •→c (new)→a (new)→r (new)  │ 3             │ car
 insert cat    │ •→c→a→t (new)              │ 1             │ cat
 insert cart   │ •→c→a→r→t (new)            │ 1             │ cart
```

### Reading the diagram

The path from the root through `c`, `a`, `r` to the new `t` is tinted active, and "cat" is tinted found. **"car" is now both a word and a prefix.** Predict what happens with "dog": it shares no letters with the others. How many nodes does it create?

### What an interviewer will push on

*"What if a word is a prefix of another stored word?"* "The word-end flag handles it: the node for the shorter word is flagged, and it also has children leading to the longer word."

*"How would you delete a word?"* "Clear the flag at its last node, then prune upward any node that has no children and isn't a word end, so the trie doesn't keep dead branches."

> **New words**
> - **Trie map:** a trie whose word-end nodes store a value, mapping strings to values.
> - **Prune:** removing nodes that no longer lead to any word.

### Check yourself

**1. How many nodes does "cart" create when "car" is stored, and which?**
One: the `t` node under "car".

**2. What does inserting "car" do if "cart" is already stored?**
It creates no nodes and only sets the word-end flag on the existing "car" node.

## 5
### Insert "dog"

Now **dog**: it starts with a letter not under the root yet.

```
'd': no child 'd' under the root  →  create node "d"
'o': no child                      →  create node "do"
'g': no child                      →  create node "dog"
mark "dog" as a word end
```

The picture now shows the full trie. The words already stored are tinted found (car, cart, cat), the new path d → o → g is tinted active.

```
                •
              /   \
            c       d
            │       │
            a       o
           / \      │
          r*  t*    g*
          │
          t*
```

### Nodes and sharing, counted

```
words:               car (3)  cat (3)  cart (4)  dog (3)    = 13 letters
nodes (not counting the root):  c, a, r, t, t, d, o, g       =  8 nodes
```

Thirteen letters stored in eight nodes. The root has two children (`c` and `d`): the words split into two families right at the first letter.

### The root has up to 26 children

For lowercase English, the root could have 26 children, one per starting letter. Each of them roots a subtree of all words beginning with that letter. This is the idea behind a dictionary's alphabetical sections, made recursive at every level.

### Memory cost, honestly

Tries are fast but can be memory-hungry. Each node holds a dictionary (or a 26-slot array). In Python, an empty dict costs about 64 bytes, so a million nodes can take well over 64 MB. Techniques to shrink it:

- **Compressed tries (radix trees):** merge chains of single-child nodes into one edge labelled with a string. In our trie, `d → o → g` becomes a single edge labelled "dog". Used in routers and databases
- **Arrays of 26 pointers:** faster, but wasteful if most slots are empty
- **Store words in a sorted array and binary-search** for prefix queries: far less memory, O(L log n) per query, perfect when the set is fixed

```
trie:               O(L) per query, higher memory
sorted array + bisect:  O(L log n) per query, lowest memory
hash set:           O(L) exact lookups only, no prefix queries
```

The right answer in an interview: *"A trie, unless memory is tight or the set is static, where a sorted array with binary search might do."*

### A trie of numbers: the binary trie

The same idea works on **bits** instead of letters: a **binary trie** stores numbers bit by bit, each node having up to two children (0 and 1). It solves "maximum XOR of two numbers" quickly: for each number, walk the trie preferring the opposite bit at each level. That problem links this lesson to the next one on bit tricks.

### Trace table

```
 operation     │ walk                       │ nodes created │ marked as word
───────────────┼────────────────────────────┼───────────────┼───────────────
 insert cat    │ •→c→a→t (new)              │ 1             │ cat
 insert cart   │ •→c→a→r→t (new)            │ 1             │ cart
 insert dog    │ •→d (new)→o (new)→g (new)  │ 3             │ dog
```

### Reading the diagram

Two branches leave the root: `c` leading to the car/cat/cart family and `d` leading to dog. The `d → o → g` path is tinted active. **Eight nodes now hold thirteen letters.** Predict the cost of asking "does anything start with ca?" in this trie: how many steps does it take, and does it depend on the four words stored?

### What an interviewer will push on

*"What are the drawbacks of tries?"* "Memory: each node carries a map or array, so a trie can use far more space than the raw words. Compressed (radix) tries merge single-child chains, and for a fixed set, a sorted array with binary search can be leaner."

*"What is a binary trie used for?"* "Storing numbers bit by bit to answer questions like the maximum XOR of two numbers by walking down, always choosing the opposite bit when possible."

> **New words**
> - **Radix tree (compressed trie):** a trie where chains of single-child nodes are merged into one edge labelled with a string.
> - **Binary trie:** a trie over the bits of numbers, with two children per node.

### Check yourself

**1. How many nodes does the trie have after the four inserts, and how many letters were stored?**
Eight nodes (not counting the root), for thirteen letters.

**2. What is a cheaper alternative to a trie for a fixed word list?**
A sorted array searched with binary search, which uses less memory but is slower per query.

## 6
### startsWith("ca"): the prefix query

Is there any stored word starting with **ca**? Walk the letters:

```
root →'c'→ node "c"  →'a'→ node "ca"   (both exist)  →  True
```

The caption: *"Lookup time depends on the query length, not on how many words are stored. That is what autocomplete relies on."* The picture shows `c` and `ca` tinted active, and the four stored words tinted found.

The cost is **2 steps**, as the title says: `startsWith('ca') costs O(2)`. It doesn't matter whether the trie has four words or four million.

### Listing every word with that prefix

Once at the node for "ca", **every word with that prefix lies in its subtree.** Collect them with a depth-first walk:

```python
def words_with_prefix(self, prefix):
    node = self._walk(prefix)
    if node is None:
        return []
    out = []
    def collect(n, path):
        if n.is_word:
            out.append(prefix + path)
        for ch, child in sorted(n.children.items()):      # sorted: alphabetical output
            collect(child, path + ch)
    collect(node, "")
    return out

trie.words_with_prefix("ca")      # ['car', 'cart', 'cat']
```

The cost: O(L) to reach the node, plus the size of the subtree you visit (the output size, roughly). That's the autocomplete behaviour: walk to the prefix, then list a few completions below it. To return only the top k, stop after k results, or use stored scores.

### What the three queries return on our trie

```
search("car")          True     the node for "car" exists and is a word
search("ca")           False    the node exists but is not a word end
search("card")         False    no child 'd' under "car"
startsWith("ca")       True
startsWith("do")       True
startsWith("cb")       False    no child 'b' under "c"
```

The difference between `search` and `startsWith` is exactly the final check of the word-end flag. This is the most common source of mistakes: returning `node is not None` for `search` (which would say "ca" is a word).

### Word search with a trie

A famous use: **Word Search II**: *given a grid of letters and a list of words, find all the words that can be traced through adjacent cells.* Searching each word separately repeats work. Instead, put all the words into a trie and run **one** DFS from each cell, walking the trie as you walk the grid. If the current path isn't a prefix in the trie, stop immediately (a prune!). That ties together backtracking, pruning and the trie.

```python
def find_words(board, words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.is_word = w                       # store the word itself at the end
    rows, cols, found = len(board), len(board[0]), []
    def dfs(r, c, node):
        ch = board[r][c]
        nxt = node.children.get(ch)
        if nxt is None:
            return                             # no word starts with this path: prune
        if nxt.is_word:
            found.append(nxt.is_word)
            nxt.is_word = False                # don't report it twice
        board[r][c] = "#"                      # mark the cell
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] != "#":
                dfs(nr, nc, nxt)
        board[r][c] = ch                       # unmark
    for r in range(rows):
        for c in range(cols):
            dfs(r, c, root)
    return found
```

### Other uses

| Problem | How the trie helps |
|---|---|
| Autocomplete / search suggestions | Walk to the prefix, list completions |
| Spell checker | Find words within a small edit distance by walking branches |
| Longest common prefix of many words | Walk down while a node has exactly one child and isn't a word end |
| Word Search II | One DFS guided by the trie |
| Replace Words (stemming) | Find the shortest stored prefix of each word |
| IP routing | Longest-prefix match on a binary trie |
| Maximum XOR of two numbers | A binary trie of bits |

### The whole answer, in one minute

> "A trie stores words as paths in a tree: each edge is a letter, each node represents a prefix, and a flag marks where a word ends. Words with a shared prefix share their path. Insert, search and prefix check all walk one node per letter, so they cost O(L) in the length of the word, independent of how many words are stored; that's why it suits autocomplete. Search must also check the word-end flag, while startsWith only needs the node to exist. To list completions, I walk to the prefix node and do a DFS of its subtree. The cost is memory, since every node holds a map, so for a static word set I might use a compressed trie or a sorted array with binary search instead. Tries also prune backtracking search, as in Word Search II, and a binary trie solves the maximum XOR problem."

### Reading the diagram

The path `•→c→a` is tinted active, and every word node is tinted found. **Two edges were enough to answer the question.** Say how many steps `startsWith("cart")` and `startsWith("cow")` would take, and which one fails and where.

### What an interviewer will push on

*"What's the time complexity of looking up a prefix?"* "O(L) where L is the prefix length: one step per letter. It doesn't depend on the number of words stored."

*"Implement search versus startsWith."* "Both walk the letters from the root and fail if a child is missing. startsWith returns true if the walk finishes; search also requires the final node's word-end flag to be set."

*"Word Search II: why use a trie?"* "Searching each word separately repeats work. With all the words in one trie, a single DFS from each cell follows the trie, and I can stop as soon as the current path isn't a prefix of any word."

> **New words**
> - **Completion:** a stored word that starts with the typed prefix.
> - **Longest-prefix match:** finding the longest stored prefix that matches an input, used in network routing.
> - **Stemming (here):** replacing a word by a shorter root found in a dictionary.

### Check yourself

**1. How many steps does `startsWith("ca")` take in our trie?**
Two, one per letter of the prefix.

**2. What is the only difference between `search` and `startsWith`?**
`search` also checks that the final node is flagged as a word end.

**3. Why is a trie better than a loop over each word in Word Search II?**
One DFS guided by the trie searches for all words at once and prunes any path that isn't a prefix of some word.
