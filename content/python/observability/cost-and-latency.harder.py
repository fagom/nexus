# %% [task] Harder: stop before the budget is blown
# Write class `Budget(limit)` with `charge(user, cents)`: raise `OverBudget` (recording nothing) if the
# user's total would exceed `limit`, reject negative amounts with `ValueError`, and stay exact when many
# threads charge at once.
# %% [starter]
class OverBudget(Exception):
    pass

class Budget:
    def __init__(self, limit):
        self.limit, self.spent = limit, {}

    def charge(self, user, cents):
        total = self.spent.get(user, 0) + cents
        if total > self.limit:
            raise OverBudget(user)
        import time; time.sleep(0.001)
        self.spent[user] = total
# %% [solution]
import threading

class OverBudget(Exception):
    pass

class Budget:
    def __init__(self, limit):
        self.limit, self.spent, self.lock = limit, {}, threading.Lock()

    def charge(self, user, cents):
        if cents < 0:
            raise ValueError("negative")
        with self.lock:
            total = self.spent.get(user, 0) + cents
            if total > self.limit:
                raise OverBudget(user)
            self.spent[user] = total
# %% [check]
import threading
b = Budget(20)
results = []
def work():
    try:
        b.charge("u", 1)
        results.append(1)
    except OverBudget:
        pass
ts = [threading.Thread(target=work) for _ in range(50)]
for t in ts: t.start()
for t in ts: t.join()
assert len(results) == 20 and b.spent["u"] == 20, (len(results), b.spent)
try:
    b.charge("u", -5)
    raise AssertionError("negative")
except ValueError:
    pass
