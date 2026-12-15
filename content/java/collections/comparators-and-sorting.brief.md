### What this is about
"Page 2" by offset repeats or skips items when new ones arrive. **Keyset pagination** instead asks for what comes after the last item seen, which needs a total, well-defined order.

### What you need to know
- `Comparator.comparingLong(Post::created).thenComparingLong(Post::id)`.
- `reversed()` flips the whole chain.
- Ties must be broken, or order can change between calls.
- "After the cursor" means `compare(post, after) > 0` in that order.

### What you'll do
Run the first cell to see sort stability. Then do the task.

## Task 1
Write `static List<Post> page(List<Post> posts, Post after, int size)` in `Feed`.
- Order: newest `created` first, then larger `id` first.
- `after` is the previous page's last post, `null` for the first page.
- **Return** the next `size` posts, with no repeats even if newer posts appeared in between.
