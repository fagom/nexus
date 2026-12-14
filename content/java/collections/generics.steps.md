## 1
One method serves `List<String>` and `List<Order>`, and the compiler knows the result type, so no cast is needed. Before generics, a list held `Object`, and putting the wrong thing in failed much later, at the line that cast it back. Generics move that failure to the line that inserts it, at compile time.

## 2
With an unbounded `T` you may only call `Object` methods. The bound says T can be compared with itself or with a parent type, so `max` can call `compareTo`. `? extends` is for reading from a producer and `? super` for writing into a consumer, often remembered as PECS.

## 3
At run time `List<String>` and `List<Integer>` are both just `List`. That is why you cannot write `new T[]`, `instanceof List<String>` or overload two methods that differ only in type argument. A raw type or unchecked cast can sneak an `Integer` into a list of strings, failing later where it is read.
