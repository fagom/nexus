## Real costs and memory

Lookup costs the length of the key regardless of how many keys exist, but a node per character uses much memory. Compressed (radix) tries and finite-state structures shrink it.

## Where it is used

Autocomplete, IP routing by longest prefix, and URL routers in web frameworks.

## A worked example

```python
class Trie:
    def __init__(self):
        self.root = {}

    def insert(self, word):
        node = self.root
        for ch in word:
            node = node.setdefault(ch, {})
        node["$"] = True

    def _walk(self, s):
        node = self.root
        for ch in s:
            node = node.get(ch)
            if node is None:
                return None
        return node

    def search(self, word):
        node = self._walk(word)
        return node is not None and "$" in node

    def starts_with(self, prefix):
        return self._walk(prefix) is not None
```

After inserting `car` and `cart`, `search("ca")` is false and `starts_with("ca")` is true. Each operation costs the length of the word, whatever the number of words stored.

## Where it wins

Autocomplete, spell checking, longest-prefix matching in network routing and searching a letter grid for many words at once. In the last, walking the grid and the trie together abandons a path the moment no word starts that way, instead of running one search per word.

A trie of numbers' bits answers “which stored number gives the largest XOR with x”: at each bit, prefer the opposite branch.

## Cost and alternatives

Memory is the drawback: a node with a map for each character can use far more than the strings themselves. A radix tree merges chains of single children. A sorted list with binary search also finds a prefix range, in O(log n), with far less memory.

## Common mistakes

- Forgetting the end marker.
- Using a character as the marker that can appear in words.
- Deleting a node that other words still use.
- Collecting all completions before taking the top few.

## What interviewers probe

Compare with a hash set: same cost for exact lookup, but only the trie handles prefixes and ordered traversal. For a typeahead design, store the best few suggestions at each node so a query is a single walk, update them offline from query logs, shard by first letters and cache the popular prefixes near users.

## Check yourself

**How would you support a wildcard such as `c.t`?** At the dot, recurse into every child.

**How many nodes for `car`, `cat`, `cart`, `dog`?** Root plus c, a, r, t (under a), t (under r), d, o and g: nine.

## Practice problems

1. **Implement a trie** with insert, search and prefix check.
2. **Search with wildcards.** At a dot, try every child recursively.
3. **Replace words with their root.** Walk each word until an end marker appears.
4. **Longest word built one letter at a time.** Depth-first search only through nodes that are themselves words.
5. **Search suggestions.** For each typed prefix, return up to three matches in order; storing them on the node makes each query a single step.
6. **Word search II.** Insert all words, walk the grid and the trie together, remove words once found and prune empty branches.
7. **Maximum XOR of two numbers.** A binary trie of 32 levels, preferring the opposite bit.

For the grid problem, explain the saving: a search per word repeats the same walks, while one trie shares them and stops as soon as no word continues.

Decide the node representation before coding. A nested dictionary is quick to write. A class with a map and a flag is clearer. An array of 26 children is fastest and uses the most memory.

Test an empty string if it is allowed, a word that is a prefix of another, inserting the same word twice and a search for something longer than any stored word. Give the cost as the length of the query, plus the size of the subtree when listing completions.

## Before you move on

Estimate memory for your case: the number of distinct prefixes times the size of a node. A million words can mean several million nodes, which is why production systems often use compressed forms.

## In one minute

Words share their prefixes in a tree of letters, so lookups cost the length of the query and prefix searches come free.
