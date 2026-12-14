# %% [task] Harder: money that cannot be wrong
# Make `Amount(cents, currency)` immutable and comparable by value. Reject non-integer cents and a
# currency that is not three capital letters with `ValueError`. Adding different currencies raises
# `ValueError`. Equal amounts must count once in a set.
# %% [starter]
class Amount:
    def __init__(self, cents, currency):
        self.cents, self.currency = cents, currency

    def __add__(self, other):
        return Amount(self.cents + other.cents, self.currency)
# %% [solution]
from dataclasses import dataclass

@dataclass(frozen=True)
class Amount:
    cents: int
    currency: str

    def __post_init__(self):
        if type(self.cents) is not int:
            raise ValueError("cents must be an int")
        if not (len(self.currency) == 3 and self.currency.isalpha() and self.currency.isupper()):
            raise ValueError("bad currency")

    def __add__(self, other):
        if other.currency != self.currency:
            raise ValueError("different currencies")
        return Amount(self.cents + other.cents, self.currency)
# %% [check]
def refused(f):
    try:
        f()
    except (ValueError, AttributeError):
        return True
    return False
a = Amount(5, "EUR")
assert a + Amount(1, "EUR") == Amount(6, "EUR")
assert len({a, Amount(5, "EUR")}) == 1
assert refused(lambda: Amount(1.5, "EUR")) and refused(lambda: Amount(1, "eu"))
assert refused(lambda: a + Amount(1, "USD"))
assert refused(lambda: setattr(a, "cents", 9)), "must be immutable"
