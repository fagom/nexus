## 1
The list is 1 → 2 → 3 → 4 → 5 → 6, and 6 points back to 3, so walking it never ends. A set of visited nodes detects that in O(n) time but also O(n) memory. Two pointers moving at different speeds do it with just two references, however long the list is.

## 2
Both started at node 1. After one move, `slow` is at 2 and `fast` at 3. The loop condition is `while fast and fast.next`: if the list ends, `fast` finds it first and you return false. Compare nodes by identity, not by value, since values can repeat.

## 3
`slow` is at 3 and `fast` at 5. `slow` has just entered the cycle 3 → 4 → 5 → 6, and `fast` is already going round it. From this moment both are trapped in the loop, so the only question is whether they can ever land on the same node.

## 4
`slow` moves to 4 while `fast` goes 5 → 6 → 3. It may look as if `fast` has overtaken it, but in a cycle there is no ahead or behind, only a gap. Here the gap from `fast` to `slow` is one node, and it shrinks by one each move.

## 5
Both are now on node 5, which proves there is a cycle. They must meet within one lap after `slow` enters, so the total is O(n). To find where the cycle starts, reset one pointer to the head and advance both by one; they meet at node 3.

## 6
The same idea finds the middle of an ordinary list: when `fast` reaches the end, `slow` is halfway. For an even length, decide whether you want the first or second middle and set the condition to match. Merge sort on linked lists and palindrome checks both rely on this.
