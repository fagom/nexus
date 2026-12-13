## The three lines

```
next = cur.next
cur.next = prev
prev, cur = cur, next
```

## Dummy head

When the head itself might change (removing or inserting at the front, merging), start with `dummy.next = head` and return `dummy.next`. One less special case.

## Draw it

Pointer bugs come from doing it in your head. Draw three nodes, and note which references you still hold before overwriting one.
