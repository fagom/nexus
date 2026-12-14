## 1
Think of two people editing a shared list on a plane and on the ground. When they reconnect, the result must not depend on who syncs first. No server is there to decide, so the data type itself has to carry enough information to settle it.

## 2
One adds “milk”, the other “eggs”, each to the old list. Last write wins keeps a list with only one of them. The fix is to record the operations, “add milk” and “add eggs”, so both survive the merge.

## 3
These three properties mean messages can arrive late, twice or out of order and every replica still reaches the same state. A set that only grows is the simplest example: merging is union, and union has all three properties.

## 4
Replica A at 3 and B at 2 give 5. Receiving A's state again changes nothing, because max(3, 3) is 3. Adding would have double counted.

## 5
A removed item leaves a marker so it is not revived by an old copy. A rule such as “stock never below zero” cannot be guaranteed this way.
