### What this is about
"How many times did this user act in the last minute?" is computed live when serving and again from logs for training. If the two disagree, the model is trained on something it will never see.

### What you need to know
- A **sliding window** `(now - size, now]` excludes the old edge and includes now.
- A `deque` per user lets you drop old entries from the front.
- **Tumbling windows** are fixed blocks: an event at `t` belongs to the block starting at `t - t % size`.
- A **watermark** says how late an event may be before it is ignored.

### What you'll do
Run the first cell for a few events. Then do both tasks.

## Task 1
Write the class `Window(size)` with `add(ts, user)` and `count(user, now)`.

Write `offline(events, user, now, size)`, computing the same number from the whole log of `(ts, user)`.

**Check expects** them to agree at every checked moment.

## Task 2
Write `windows(events, size, lateness)`, events being `(time, id)` in **arrival** order.
- Count distinct ids per tumbling window.
- The watermark is the largest time seen so far minus `lateness`.
- Drop an event whose window end is at or before the watermark.

**Return** `({window start: count}, number dropped)`.
