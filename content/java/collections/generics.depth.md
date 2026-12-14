## Going deeper

Generics are erased: at run time a `List<String>` and a `List<Integer>` are the same class, so you cannot test for the type argument, create `new T[]` or overload on it. `List<Integer>` is not a `List<Number>`, or a `Double` could be added. Wildcards express variance: `? extends T` for reading producers, `? super T` for consumers (PECS). Raw types switch checking off and move errors to distant casts.

## Harder questions, answered

**How do libraries read generic types for JSON?** From signatures kept on classes and fields, captured with an anonymous subclass, the "type token" idiom.

**What is heap pollution?** A collection holding an element of the wrong type through unchecked casts or generic varargs, failing later where the element is read.
