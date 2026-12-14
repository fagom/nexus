### What this is about
Models forget everything between calls, so memory is your job: what to keep for later, how to shrink a long chat, and what must expire or be deleted.

### What you need to know
- **Long-term memory** here is a `store`: `store.put(namespace, key, value)` and `store.search(namespace)`, returning items with `.key` and `.value`.
- A **namespace** such as `("users", "ada")` keeps users apart.
- **Compaction** replaces old messages with a summary.
- Text from documents must not override what the user said: that is **memory poisoning**.

### What you'll do
Run the first cell to see the store. Then do both tasks.

## Task 1
Write:
- `remember(store, user, key, fact)`: save `{"fact": fact}` under that user; the same key replaces.
- `recall(store, user)`: that user's facts as a list, sorted by key.
- `compact(model, messages, keep=4)`: with more than `keep` messages, ask the model to summarise the older ones and return `[("system", "Summary: <reply>")]` plus the last `keep`. Otherwise return them unchanged, without calling the model.

## Task 2
Write the class `Facts(ttl)`:
- `set(user, key, value, now, source)`: store or replace. A value from `"document"` must **not** replace an unexpired one from `"user"`.
- `get(user, key, now)`: the value, or `None` if missing or `ttl` or more old.
- `forget(user)`: delete everything about that user.
