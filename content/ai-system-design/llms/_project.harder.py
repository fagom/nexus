# %% [task] Harder: the stream breaks half way
# Write `collect(chunks)`: `chunks` yields strings then `None` as an explicit end marker, and may raise
# `ConnectionError`. Return `(text, complete)`; a stream that ends or fails without the marker is not
# complete.
# %% [starter]
def collect(chunks):
    return "".join(c for c in chunks if c), True
# %% [solution]
def collect(chunks):
    parts = []
    try:
        for c in chunks:
            if c is None:
                return "".join(parts), True
            parts.append(c)
    except ConnectionError:
        pass
    return "".join(parts), False
# %% [check]
def broken():
    yield "a"
    raise ConnectionError
assert collect(iter(["a", "b", None, "late"])) == ("ab", True)
assert collect(iter(["a"])) == ("a", False), "no end marker"
assert collect(broken()) == ("a", False)
assert collect(iter([None])) == ("", True)
