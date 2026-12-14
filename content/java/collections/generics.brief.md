### What this is about
Generics catch type mistakes at compile time. **Wildcards** let one method work with related types, which is why library signatures look the way they do.

### What you need to know
- A raw type turns checking off, and errors appear later.
- `<T extends Comparable<? super T>>`: things that can be compared.
- **PECS**: producer `? extends T`, consumer `? super T`.
- A `List<Integer>` is **not** a `List<Number>`.

### What you'll do
Run the first cell to see a raw type go wrong. Then do the task.

## Task 1
In class `Lib` write:
- `max(collection)`: the largest element by natural order, for any collection; empty throws `NoSuchElementException`
- `copy(from, to)`: add every element of `from` to `to`

The **signatures** matter: copying a `List<Integer>` into a `List<Number>` must compile.
