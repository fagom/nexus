## 1
List `a` is 1 → 4 → 7 and `b` is 2 → 3 → 8. Both are sorted, so the smallest remaining value is always at one of the two heads. A dummy node before the result removes the special case for the first append: you keep a `tail` pointer and return `dummy.next`.

## 2
Compare 1 with 2: 1 is smaller, so link `tail.next` to it and advance `a`. No new node is created. We only redirect existing pointers, so extra memory is O(1), unlike copying both lists into an array and sorting, which costs O(n) memory and O(n log n) time.

## 3
Now the heads are 4 and 2, so 2 is taken from `b`. After linking, move `tail` to the node just added. Forgetting to advance `tail` is a common bug: every append then overwrites the previous one, and most of the result silently disappears.

## 4
The heads are 4 and 3, and 3 wins, so `b` advances again. Taking two in a row from one list is normal; the pointers move independently. When values are equal, take from `a` first: that keeps the merge stable, which matters when sorting records by one field.

## 5
4 against 8: take 4 from `a`. The result is 1, 2, 3, 4. Every step consumes exactly one node, so the number of comparisons is at most the total length minus one, giving O(m + n) time regardless of how the values are interleaved.

## 6
7 is smaller than 8, so it is appended and `a` becomes empty. The loop condition is `while a and b`, so it stops here. There is nothing left to compare against, which is why the remainder can be handled in a single operation.

## 7
Attach the rest with `tail.next = a or b`. Here that links 8. One pointer assignment moves any number of remaining nodes, because they are already chained in order. The final list is 1, 2, 3, 4, 7, 8. Test with one list empty as well.

## 8
For k lists with N nodes in total, a heap of the current heads gives O(N log k): each node is pushed and popped once. Merging pairs in rounds costs the same. Merging them one after another into one growing list costs O(N·k), the answer interviewers hope you avoid.
