### What this is about
In Python a variable is a **name** pointing at an object, not a box holding a value. Misunderstand that and lists change "by themselves". You see it happen, then fix two classic bugs.

### What you need to know
- `y = x` gives the same list a second name.
- Lists can be changed in place (**mutable**); strings and numbers cannot.
- A default such as `tags=[]` is created **once**, when the function is defined.
- `decimal.Decimal` does exact decimal arithmetic; `float` does not.

### What you'll do
Run the first cells and predict each output before you do. Then do the three tasks.

## Task 1
Write `with_item(items, item)` returning a **new** list with `item` at the end. The list passed in must not change.

## Task 2
`add_tag(tag, tags=[])` keeps tags from earlier calls. Fix it: with no list given, start a fresh one each time; with a list given, add to that list.

## Task 3
Write `to_cents(text)`: `" 19.99 "` becomes `1999`, rounding half up.

Raise `ValueError` for anything that is not a number from 0 to 1,000,000, including `"nan"`, `"inf"`, an empty string and `None`.
