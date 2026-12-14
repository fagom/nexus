# %% [task] Harder: paging that cannot loop for ever
# Write generator `items(fetch, max_pages=100)`: `fetch(cursor)` returns `(items, next_cursor)`. Yield
# items lazily; raise `RuntimeError` on a repeated cursor or after `max_pages` pages.
# %% [starter]
def items(fetch, max_pages=100):
    rows, cursor = fetch(None)
    while cursor is not None:
        more, cursor = fetch(cursor)
        rows += more
        max_pages -= 1
        if max_pages < 0:
            break
    yield from rows
# %% [solution]
def items(fetch, max_pages=100):
    cursor, seen = None, set()
    for _ in range(max_pages):
        rows, cursor = fetch(cursor)
        yield from rows
        if cursor is None:
            return
        if cursor in seen:
            raise RuntimeError("repeated cursor")
        seen.add(cursor)
    raise RuntimeError("too many pages")
# %% [check]
calls = []
def fetch(c):
    calls.append(c)
    return [c or 0], (c or 0) + 1
g = items(fetch)
assert next(g) == 0 and len(calls) == 1, "do not fetch ahead"
def fails(f, **kw):
    try:
        list(items(f, **kw))
    except RuntimeError:
        return True
    return False
assert fails(lambda c: (["x"], "same")), "repeated cursor"
assert fails(fetch, max_pages=5), "page limit"
assert list(items(lambda c: ([1, 2], None))) == [1, 2]
