## Going deeper

Arrays have fixed length and are covariant: a `String[]` can be assigned to `Object[]`, and storing an `Integer` then fails at run time. `Arrays.equals` and `Arrays.hashCode` compare contents, while the array's own methods compare identity. Strings are immutable, so concatenating in a loop copies repeatedly; use `StringBuilder`. A `char` is a UTF-16 code unit, so an emoji takes two and `length()` is not the number of visible characters. Use `codePoints()` for that, and `toLowerCase(Locale.ROOT)` for machine identifiers, because some locales change the letter `i`.

## Harder questions, answered

**Why compare strings with `equals`?** `==` compares references; literals are interned and happen to match, while strings built at run time do not.

**Is it safe to keep secrets in a `String`?** It cannot be erased and may appear in heap dumps. A `char[]` or `byte[]` can be cleared, which narrows the window without closing it.

## A worked example

Reversing an array in place needs two indexes and one temporary value:

```java
static void reverse(int[] a) {
    for (int i = 0, j = a.length - 1; i < j; i++, j--) {
        int t = a[i]; a[i] = a[j]; a[j] = t;
    }
}
```

For `[1, 2, 3, 4, 5]` the pairs (1,5) and (2,4) swap and the loop stops with 3 in the middle. It does n/2 swaps, allocates nothing, and also handles empty and one-element arrays without a special case.

Growing an array shows the other side. `Arrays.copyOf(a, a.length * 2)` allocates a new block and copies every element. Doubling keeps the average cost of an append constant, because copies of size 1, 2, 4, 8 and so on add up to less than twice the final size. This is what `ArrayList` does for you, growing by about half each time.

## Common mistakes

- Printing an array directly gives something like `[I@1b6d3586`. Use `Arrays.toString`, or `deepToString` for nested arrays.
- `a.equals(b)` compares identity. Use `Arrays.equals`.
- `int[][] grid = new int[3][4]` is three separate arrays, not one block. Looping by row, then column, is much faster than the other way round.
- `Arrays.asList(intArray)` produces a list with one element, the array itself.
- `clone` copies the slots only, so an array of objects shares the objects with the original.

## What interviewers probe

Expect to be asked why access is O(1) and insertion O(n), when a linked list wins, and what cache locality means in practice. A good answer says that linked lists rarely win: finding the position is already O(n), and every step follows a pointer to memory that is probably not cached.

## Check yourself

**Why is inserting at the front of an array slow?** Every existing element has to move one slot to make room, so the cost grows with the length. A queue that removes from the front should use `ArrayDeque`, which moves indexes around a circular buffer and leaves the elements where they are.

## Before you move on

Say aloud what each operation on an array costs, and why.

## In one minute

One contiguous block with a fixed length, indexed in constant time and friendly to the cache.
