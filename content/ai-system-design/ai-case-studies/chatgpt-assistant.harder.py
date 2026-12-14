# %% [task] Harder: a fair rate limit on tokens
# Write class `TokenLimit(capacity, per_second)` with `allow(user, tokens, now)`: a token bucket per user,
# full at first. A refused request spends nothing. A request larger than the capacity is always refused.
# %% [starter]
class TokenLimit:
    def __init__(self, capacity, per_second):
        self.used = 0
        self.capacity = capacity

    def allow(self, user, tokens, now):
        self.used += tokens
        return self.used <= self.capacity
# %% [solution]
class TokenLimit:
    def __init__(self, capacity, per_second):
        self.capacity, self.rate, self.buckets = capacity, per_second, {}

    def allow(self, user, tokens, now):
        level, last = self.buckets.get(user, (self.capacity, now))
        level = min(self.capacity, level + (now - last) * self.rate)
        ok = tokens <= level
        self.buckets[user] = (level - tokens if ok else level, now)
        return ok
# %% [check]
b = TokenLimit(100, 10)
assert b.allow("a", 80, 0) and not b.allow("a", 30, 0) and b.allow("a", 20, 0), "refusals cost nothing"
assert b.allow("b", 100, 0), "each user has a bucket"
assert b.allow("a", 50, 5)
assert not b.allow("a", 101, 1000) and b.allow("a", 100, 1000)
