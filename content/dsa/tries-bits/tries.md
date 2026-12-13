## Costs

Insert, search and prefix check are O(L) for a word of length L. Memory can be large: up to one node per character. Arrays of 26 children are fast but wasteful; maps are smaller.

## Versus a hash set

A hash set answers "is this word present?" just as fast, but cannot answer "which words start with…?" without scanning everything.

## Where it appears

Autocomplete (often with the top suggestions cached at each node), spell checking, IP longest-prefix routing (a binary trie), and pruning a grid word search for many words at once.
