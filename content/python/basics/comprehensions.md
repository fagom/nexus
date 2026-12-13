## Reading order

The `for` clauses read left to right like nested loops: `[cell for row in grid for cell in row]`.

## Lazy form

`sum(x * x for x in values)` never builds the intermediate list.
