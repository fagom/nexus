## 1
The number 5 is `0101` and 6 is `0110`. XOR sets a bit where the two differ, giving `0011`, which is 3. XOR has three useful properties: `x ^ x = 0`, `x ^ 0 = x`, and order does not matter. Together they solve “find the value that appears once” without any extra memory.

## 2
The array is `[4, 1, 2, 1, 2]`, where every value but one appears twice. Start with 0 and XOR in the first value, 4. The running result is 4. A hash set would also work but needs O(n) memory.

## 3
XOR in 1: `100 ^ 001 = 101`, which is 5. The running value is no longer any particular element. It is the combined parity of every bit seen so far: each bit is 1 if it has appeared an odd number of times.

## 4
XOR in 2: `101 ^ 010 = 111`, which is 7. Nothing can be read from the value yet. The point is that whatever we add a second time will remove itself exactly, however far apart the two copies are.

## 5
The second 1 cancels the first: `111 ^ 001 = 110`, or 6. Only the contributions of 4 and 2 remain. Because the operation is commutative and associative, the order of the array has no effect on the final result.

## 6
The second 2 cancels as well, leaving 4, the value that appeared once. One pass, O(1) space. If two values appear once, XOR everything, then split the numbers by any set bit of the result and repeat in each group.

## 7
`x & (x - 1)` removes the lowest set bit, so looping until zero counts the ones. `x & -x` keeps only that bit, which Fenwick trees rely on. A bitmask also represents a chosen set of up to about 20 items in subset dynamic programming.
