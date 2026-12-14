## 1
An `ArrayList` holds an `Object[]` and a `size`. `get(i)` reads the array directly, O(1). The capacity is usually bigger than the size, so most appends just write into a free slot. Elements are references, so a list of a million `Integer` values is a million separate small objects plus the array.

## 2
When the array is full, a new one about 1.5 times larger is allocated and the references are copied over. Going from 10 to a million takes around thirty such copies. If you know the count, `new ArrayList<>(expected)` avoids them. The array does not shrink on its own after removals.

## 3
Each element is copied only a few times over the life of the list, so an append costs O(1) amortised. Inserting or removing at the front is O(n) because everything shifts. `LinkedList` avoids shifting but must walk to the position and allocates a node per element, so it rarely wins in practice.
