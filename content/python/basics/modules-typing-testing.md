## Organising

A module is a file; a package is a directory of modules. Keep one idea per module and depend in one direction.

## Types

`list[int]`, `dict[str, float]`, `int | None`, `Callable`, `TypedDict` and `Protocol` cover most cases. A checker such as mypy or pyright reads them.

## Tests

Arrange, act, assert. One behaviour per test, named after it.
