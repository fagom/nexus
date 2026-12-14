## 1
Java always passes by value, and for objects the value being passed is the reference. So `add(list)` gives the method its own copy of the reference, pointing at the very same list. Nothing about the list itself is copied, which is cheap for large objects but means the method can change your data.

## 2
Inside the method, `items.add("x")` is visible to the caller because both references reach one object. But `items = new ArrayList<>()` only redirects the method's local copy, and the caller still holds the original list. A method that swaps two parameters therefore does nothing useful, a classic interview question.

## 3
Strings cannot change, so `s.toUpperCase();` on its own line does nothing: you must assign the result. Immutability makes strings safe as map keys and between threads. It also means concatenating inside a loop copies the text each time, O(n²) overall; use `StringBuilder`. Compare contents with `equals`, never `==`.
