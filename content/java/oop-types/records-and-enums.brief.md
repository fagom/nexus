### What this is about
A **record** is a short way to write a data class. It is only truly immutable if what it holds is too. Enums list fixed values, and input from outside will not always match them.

### What you need to know
- A **compact constructor** `Order { ... }` validates and can reassign parameters.
- `List.copyOf` makes an unmodifiable copy.
- `Status.valueOf("paid")` throws for anything that isn't an exact name.
- `values()` lists an enum's constants; `equalsIgnoreCase` compares names.

### What you'll do
Run the first cell to see what records give you free. Then do the task.

## Task 1
Make `record Order(String id, List<String> items)` safe:
- a blank or null id, or an empty list, throws `IllegalArgumentException`
- changing the list passed in does not change the order
- the list returned by `items()` cannot change it either

In `enum Status`, write `static Status parse(String text)`: ignore case, and return `UNKNOWN` for anything unrecognised.
