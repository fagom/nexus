# %% [task] Harder: money from untrusted text
# Write `to_cents(text)`: turn a price such as `" 19.99 "` into integer cents, rounding half up. Raise
# `ValueError` for anything that is not a finite, non-negative number with a value up to 1,000,000.
# %% [starter]
def to_cents(text):
    return int(float(text) * 100)
# %% [solution]
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def to_cents(text):
    try:
        amount = Decimal(text.strip())
    except (InvalidOperation, AttributeError):
        raise ValueError(f"not a price: {text!r}") from None
    if not amount.is_finite() or not 0 <= amount <= 1_000_000:
        raise ValueError(f"not a price: {text!r}")
    return int((amount * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
# %% [check]
assert to_cents(" 19.99 ") == 1999, "exact cents"
assert to_cents("0.005") == 1, "round half up"
for bad in ["", "abc", "nan", "inf", "-1", "1e12", None]:
    try:
        to_cents(bad)
    except ValueError:
        continue
    raise AssertionError(f"{bad!r} must raise ValueError")
