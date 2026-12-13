# %% [lab] 25 | Signatures and closures
# %%
def connect(host, *, port=5432, timeout=5):
    return f"{host}:{port} (timeout {timeout}s)"

connect("db", port=6000)
# %%
def stats(*values, **options):
    total = sum(values)
    return total / len(values) if options.get("mean") else total

stats(1, 2, 3), stats(1, 2, 3, mean=True)
# %%
late = [lambda: i for i in range(3)]
bound = [lambda i=i: i for i in range(3)]
[f() for f in late], [f() for f in bound]
# %% [task] A running average
# Write `make_averager()` that returns a function. Each call takes a number and returns the average of
# all numbers seen by **that** averager.
# %% [starter]
def make_averager():
    def add(value):
        return value
    return add
# %% [solution]
def make_averager():
    seen = []

    def add(value):
        seen.append(value)
        return sum(seen) / len(seen)

    return add
# %% [check]
a, b = make_averager(), make_averager()
assert [a(10), a(20), a(30)] == [10, 15, 20], "Average everything seen so far"
assert b(4) == 4, "Each averager keeps its own numbers"
