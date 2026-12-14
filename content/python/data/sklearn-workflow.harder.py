# %% [task] Harder: a split that does not leak
# Write `split_by_user(users, test_fraction=0.25)`: given the user of each row, return
# `(train_indices, test_indices)` so no user is in both, the choice is the same on every run (use a
# `hashlib` hash of the user), and both are lists in row order.
# %% [starter]
def split_by_user(users, test_fraction=0.25):
    cut = int(len(users) * (1 - test_fraction))
    return list(range(cut)), list(range(cut, len(users)))
# %% [solution]
import hashlib

def split_by_user(users, test_fraction=0.25):
    def is_test(u):
        return int.from_bytes(hashlib.sha256(str(u).encode()).digest()[:8], "big") / 2**64 < test_fraction
    test = [i for i, u in enumerate(users) if is_test(u)]
    chosen = set(test)
    return [i for i in range(len(users)) if i not in chosen], test
# %% [check]
users = [f"u{i % 200}" for i in range(2000)]
train, test = split_by_user(users)
assert not {users[i] for i in train} & {users[i] for i in test}, "a user is on both sides"
assert sorted(train + test) == list(range(2000))
assert 0.15 < len(test) / 2000 < 0.35
again = split_by_user(list(reversed(users)))
assert {users[i] for i in test} == {users[::-1][i] for i in again[1]}, "membership must not depend on order"
