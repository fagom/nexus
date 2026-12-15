## 1
Allocation just moves a pointer forward in a thread-local buffer inside the young generation, about as cheap as it gets. Most objects, such as request data and temporary strings, die almost immediately. The collector is built around that observation, called the generational hypothesis.

## 2
A young collection finds what is still referenced, copies it elsewhere and treats the whole area as free. Dead objects cost nothing. If 2% survive, the pause is small even when gigabytes were allocated. Allocating less still helps, because it makes collections less frequent.

## 3
Objects that survive several collections are promoted. Old collections are costlier and rarer. A cache without a size limit, a static map that only grows or an unremoved listener keep objects reachable for ever; the old generation fills and collections run back to back before `OutOfMemoryError`.
