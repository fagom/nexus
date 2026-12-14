## 1
`from shop.pricing import total` shows where a name comes from; `import *` hides it. Code at the top level runs on first import, so put script behaviour under `if __name__ == "__main__":`. Circular imports usually mean two modules should be one, or that a third is needed.

## 2
The hint says `pick` takes a list of strings and a count and returns a list. A checker such as mypy or pyright finds a `None` passed where a string is needed before the program runs. Use `str | None` for optional values. Python itself ignores hints.

## 3
`def test_total(): assert total([]) == 0` is a complete pytest test; files named `test_*.py` are found automatically. Cover empty input, one item and the boundary. `pytest.raises(ValueError)` checks failures. Run the tests on every change, so that a break is found within minutes.
