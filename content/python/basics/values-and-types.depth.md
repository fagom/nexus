## Identity and equality

`==` asks whether two objects have equal values. `is` asks whether they are the same object. Use `is` for `None`, `True`, `False` and sentinel objects, and `==` for everything else. CPython reuses some small integers and short strings, so `is` can appear to work on values in a quick experiment and then fail on larger ones. That is an implementation detail, not a rule to build on.

## Mutable and immutable

Numbers, strings, bytes, tuples and frozensets cannot change after creation. Lists, dicts, sets and most class instances can. An immutable object is safe to share and can be a dictionary key, provided everything inside it is also immutable: a tuple holding a list cannot be hashed.

Because assignment only binds a name, `b = a` followed by `b.append(1)` changes what both names see. A copy must be asked for. `list(a)`, `a[:]` and `dict(d)` are shallow: the new container holds the same inner objects. `copy.deepcopy` follows the whole structure, at a real cost.

## Numbers you can trust

`float` follows the IEEE 754 binary standard, so most decimal fractions are approximated. Compare with `math.isclose` when a small error is acceptable. When it is not, as with money, keep integer minor units (cents) or use `decimal.Decimal` built from strings, and decide the rounding rule explicitly. `Decimal(0.1)` carries the binary error with it; `Decimal("0.1")` does not.

Integers never overflow, which is convenient and means a hostile input can make arithmetic or conversion very slow. Recent versions of Python limit the length of integer strings they will convert by default for this reason.

## Text and bytes

`str` is a sequence of Unicode code points; `bytes` is raw data. Files, sockets and hashes deal in bytes. Decode on the way in, work with text inside, encode on the way out, and name the encoding every time. The same visible character can be composed in more than one way, so normalise with `unicodedata.normalize` before comparing user-supplied names, and use `casefold` rather than `lower` for case-insensitive matching.

## Time

A `datetime` without a time zone is ambiguous. Store and compare instants in UTC with `datetime.now(timezone.utc)`, and convert to a local zone with `zoneinfo` only for display. Daylight saving changes make some local times occur twice and others never.

## Worked example: parsing a price

An order form sends `" 19.99 "` and a quantity of `"3"`. Both are text, and the total must be exact.

```python
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def to_cents(text: str) -> int:
    try:
        amount = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError(f"not a price: {text!r}") from None
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"not a price: {text!r}")
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

total = to_cents(" 19.99 ") * int("3")   # 5997
```

Several choices are visible here. `Decimal` is built from the text, so no binary rounding happens on the way in. `Decimal("NaN")` and `Decimal("Infinity")` are valid values, which is why `is_finite` is checked; without it they would travel on into the arithmetic. A negative price is rejected because this form has no meaning for it. The rounding rule is written down rather than left to a default, since finance teams do care whether half a cent goes up or to the even neighbour. After this function the program holds an integer, which adds and compares exactly and can be stored in any database. The error message uses `!r`, so a value consisting of spaces is visible in the log instead of looking like nothing at all.

## Decisions and trade-offs

- **Tuple, list or a class?** A tuple suits a small fixed record that never changes. Once you index it by position in more than one place, a dataclass or named tuple is clearer and safer to extend.
- **Copy or share?** Copying protects you from surprise changes and costs memory and time. A clear rule helps: functions do not mutate their arguments unless their name says so.
- **`None` or an exception?** Returning `None` for "not found" is fine when the caller always expects the possibility. When absence is a bug, raise, so it is not silently carried forward.
- **Dynamic types** speed up writing and delay type errors until run time. Type hints plus a checker recover much of the safety without changing behaviour.

## How it fails

- A default such as `value = config.get("retries") or 3` replaces a deliberate `0` with 3.
- `amount * 100` on a float turns `19.99` into `1998.999…`, and `int()` truncates it to 1998.
- Two dictionaries share a nested list after a shallow copy, and editing one "corrupts" the other.
- A naive timestamp from one server is compared with an aware one from another, raising `TypeError`, or worse, two naive ones are compared and silently disagree by hours.
- `NaN` is not equal to itself, so membership tests and sorting behave strangely when data contains it.

## In production

Validate types at the boundary, where JSON, form fields and environment variables arrive as strings. Libraries such as Pydantic convert and reject in one place, so the core of the program can rely on real types. Be explicit about how large a value may be: a million-character "name" is a valid `str` and a problem.

Log values with `repr` (`%r` or `f"{value!r}"`) when debugging, so that an empty string, a trailing space and `None` are distinguishable. Never log secrets or personal data merely because they happen to be in a variable.

Memory is worth a thought at scale. Every Python object carries overhead, so ten million small objects cost far more than their raw data. Arrays from `array` or NumPy store values compactly, and streaming with generators avoids holding everything at once.
