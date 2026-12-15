## 1
A `switch` expression produces a value, so there is no variable to assign in every branch and no `break` to forget. Arrow cases never fall through. Several labels can share a branch, `case 200, 201 -> "ok"`, and a block that needs more than one line returns its value with `yield`.

## 2
With `enum Status { NEW, PAID, SHIPPED }`, a switch expression covering all three compiles without `default`. Add `REFUNDED` and every such switch fails to compile, showing you each place to update. A `default` branch would swallow the new value, and you would find out from a customer instead of from the compiler.

## 3
Put guard clauses first: `if (order == null) throw ...; if (order.isEmpty()) return 0;`. The remaining code can then assume valid input and stays at one level of indentation. Four nested `if` blocks force a reader to hold four conditions in mind at once, which is where missed cases hide.
