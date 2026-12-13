## When to use it

The input is **sorted** (or sorting is allowed), or the structure is **symmetric**: palindromes, reversing, the widest container.

## The argument you must be able to make

Each step discards one index, and you have to say why nothing is lost. For pair sums: if `a[l] + a[r] > t`, then `a[r]` added to anything at or right of `l` is also too big. For the container problem: the shorter wall limits the area, and keeping it while narrowing can only shrink the result, so move it.

## Cost

O(n) after sorting, O(1) extra space. Compare with the hash-map solution to two-sum: O(n) time but O(n) space, and it keeps the original indices.
