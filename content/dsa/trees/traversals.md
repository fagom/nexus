## Recursive skeleton

```
def walk(node):
    if not node: return
    # pre-order work
    walk(node.left)
    # in-order work
    walk(node.right)
    # post-order work
```

## Choosing an order

- Parents pass information **down** (depth, bounds, path): pre-order with arguments.
- Parents combine information **from below** (height, size, sum): post-order with return values.
- Sorted output from a BST: in-order.

## Cost

O(n) time. O(h) stack, where h is the height: O(log n) if balanced, O(n) if the tree is a chain.
