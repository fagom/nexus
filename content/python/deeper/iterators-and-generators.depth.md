## The protocol underneath

An iterable has `__iter__`, which returns an iterator; an iterator has `__next__`, which returns the next item or raises `StopIteration`. A list is iterable and makes a fresh iterator each time. A generator is its own iterator, so it can be walked once. Code that needs two passes must either accept a list or call a function that creates a new generator.

## How a generator runs

Calling a generator function runs none of its body. The first `next` runs up to the first `yield` and freezes the frame, with its local variables, until the next request. This gives laziness for free, and means errors, including argument checks placed in the body, surface only when consumption starts. `yield from` delegates to another iterable and passes its values through.

## Pipelines

Chaining generators builds a pipeline in which one item travels the whole way before the next is read. Memory stays flat, the first result arrives early and the consumer can stop at any point. `itertools.tee` duplicates a stream, but buffers everything one copy has seen and the other has not, which can quietly become the whole input.

## Worked example: following pages of an API

```python
def pages(fetch, limit=1000):
    cursor = None
    seen = set()
    for _ in range(limit):
        reply = fetch(cursor)
        yield from reply["items"]
        cursor = reply.get("next")
        if cursor is None:
            return
        if cursor in seen:
            raise RuntimeError("cursor repeated")
        seen.add(cursor)
    raise RuntimeError("too many pages")
```

The caller sees one stream of items and need not know about paging. No page is requested until the previous one has been consumed, so taking the first ten items costs one call. The page limit and the repeated-cursor check protect against a server that never ends.

## Decisions and trade-offs

- **Generator or list?** Choose the generator for large or unbounded data and early exit; the list when you need length, indexing or several passes.
- **Generator or iterator class?** A class is worth writing when the object needs methods or inspectable state.
- **Laziness** delays work and also delays failure, which can move an error far from its cause.

## How it fails

- A second loop over an exhausted generator silently yields nothing.
- A generator holding a file or connection is abandoned part way, and cleanup waits for garbage collection. Use `contextlib.closing` or consume it inside the `with`.
- `return` inside a `finally` in a generator swallows exceptions.
- `groupby` on unsorted input produces several groups for one key.

## In production

Make it clear in names and type hints (`Iterator[Row]`) that a value can be consumed only once. Bound every loop that depends on an external source. Report progress by counting items as they pass, since a lazy pipeline has no length. For jobs that must survive restarts, record the last processed cursor and resume from it, and make the processing of each item safe to repeat because the last one may be done twice.

## Debugging it

The most common surprise is an empty second pass: a generator is consumed once. If a function iterates its input twice, convert it to a list first or ask the caller for one. Because a generator body does not run until the first value is requested, a bad argument raises far from the call that supplied it; validate in a normal function that then returns the generator. In a long pipeline, insert a small stage that counts or prints items to find where they disappear.

## Testing it

Test with an empty input, a single item and a length that does not divide evenly into the batch size. To prove laziness, pass an infinite source and take a few values with `itertools.islice`; code that secretly builds a list will hang. For paginated sources, fake the fetch function and assert how many pages were requested.

## Resources inside generators

A `with` block inside a generator stays open while the generator is paused. If the consumer stops early, cleanup happens when the generator is closed, which may be later than you expect. Call `close()`, or use `contextlib.closing`, when the resource is scarce, such as a database cursor or a network connection.

## Interview follow-ups

**Iterable or iterator?** An iterable can produce an iterator; an iterator remembers a position and yields the next item. A list is the first, a generator is both.

**When is a list better?** When you need the length, indexing, several passes, or when holding the data is cheap and clearer.

**What does `yield from` do?** It delegates to another iterable and passes its values through, keeping recursive generators short.

## Under load

A generator keeps memory flat only if every stage stays lazy. One call to `sorted`, `list` or `len` in the middle brings the whole stream back into memory, so say where the pipeline must materialise and bound it there. Laziness also means errors arrive mid-stream, after earlier items have been processed. Decide what that does to partial output: write to a temporary location and rename on success, or record a checkpoint so a rerun can skip what is done.

## Check yourself

Can you say why `sum(x * x for x in data)` needs no extra list while `sum([x * x for x in data])` builds one? Can you predict what a second `for` loop over the same generator prints? And can you name the line at which an exception raised inside a generator appears to the caller? It is raised from the `next` call, and therefore from the loop that consumes it, not from where the generator was created.
