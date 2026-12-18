### What this is about
A marketplace lists plugins and where to fetch them. You validate a marketplace file, classify source types and resolve `name@marketplace` the way an install does.

### What you need to know
- `name`, `owner` and `plugins` are required; each entry needs `name` and `source`.
- Relative sources start with `./` and never contain `..`; the entry name is the install id.
- Missing source directories pass validation but fail at install.

### What you'll do
Run the cell to see a marketplace. Then do the tasks.

## Task 1
Write `validate_marketplace(data, dirs)` returning `(errors, warnings)`.

## Task 2
Write `describe_source(source)` returning `(kind, detail)`.

## Task 3
Write `find_plugin(marketplaces, ref, manifests)` raising clear errors.
