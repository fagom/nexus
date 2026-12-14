## 1
Turn 1 → 2 → 3 → 4 into 4 → 3 → 2 → 1 without creating nodes. A singly linked node only knows its successor, so once you overwrite `cur.next` the remainder is unreachable unless you saved it. Three references are enough: `prev`, `cur` and `nxt`. Say the invariant aloud: everything before `cur` is already reversed.

## 2
Save `nxt = cur.next`, then point node 1 back at `prev`, which is empty. So 1 becomes the new tail. Then `prev = cur` and `cur = nxt`. The order of these four lines is the whole algorithm, and swapping any two of them loses or loops the list.

## 3
Node 2 now points to 1. There are two separate chains: the reversed part, 2 → 1, and the untouched part, 3 → 4, reached through `cur`. Drawing those two chains is the quickest way to check your code on paper during an interview.

## 4
Node 3 points to 2, so the reversed chain is 3 → 2 → 1. Each iteration does a constant amount of work and moves one node from the remaining list to the front of the reversed one, much like moving cards from one pile to another.

## 5
Node 4 points to 3 and `cur` becomes empty, ending the loop. To reverse only a section, or in groups of k, you remember the node before the section and reconnect both ends afterwards. That variant is where most of the difficulty lies.

## 6
Return `prev`, not `head`: the old head is now the last node. Time is O(n) and space O(1). A recursive version is shorter to write but uses O(n) call stack, and Python's default limit of about 1,000 frames makes it fail on long lists.
