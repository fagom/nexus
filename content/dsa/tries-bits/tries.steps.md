## 1
A trie begins as a single root. Each node holds a map from letter to child and a flag saying whether a word ends there. A hash set can tell you whether a word exists, but not which words start with `ca`; a trie answers that directly by walking two edges.

## 2
Inserting `car` creates three nodes, c, a and r, and marks r as the end of a word. The cost is one step per letter, independent of how many words are already stored. In Python a nested dictionary with a special end key is enough.

## 3
For `cat`, the nodes c and a already exist, so only t is added. The shared prefix is stored once. Savings are large when words overlap heavily, as with URLs or product codes, but each node's map costs memory, sometimes more than the raw strings.

## 4
`cart` extends the path past `car` with a t. The r node keeps its end flag, so both `car` and `cart` are words. Without the flag you could not tell a stored word from a mere prefix of another one.

## 5
`dog` shares nothing and branches from the root. Deleting a word means clearing its flag and then removing nodes that have no children and no flag, working back up the path, a detail worth mentioning if asked.

## 6
To find words starting with `ca`, walk c then a, and collect everything beneath by depth-first search. The walk is O(prefix length), and the collection costs the size of that subtree. Autocomplete systems cache the top results at each node to avoid that second part.
