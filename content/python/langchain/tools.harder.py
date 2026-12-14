# %% [task] Harder: a tool that defends itself
# Write `refund(orders, user, order_id, done)`: `orders` maps id to `{"user", "status", "cents"}`. Refund
# only the caller's own `"delivered"` orders of at most 5000 cents, once. Return `"refunded"`,
# `"already"`, `"not found"`, `"not allowed"` or `"needs review"`; `done` is a set recording refunds.
# %% [starter]
def refund(orders, user, order_id, done):
    done.add(order_id)
    return "refunded"
# %% [solution]
def refund(orders, user, order_id, done):
    order = orders.get(order_id)
    if order is None or order["user"] != user:
        return "not found"
    if order_id in done:
        return "already"
    if order["status"] != "delivered":
        return "not allowed"
    if order["cents"] > 5000:
        return "needs review"
    done.add(order_id)
    return "refunded"
# %% [check]
orders = {1: {"user": "ada", "status": "delivered", "cents": 900},
          2: {"user": "bo", "status": "delivered", "cents": 900},
          3: {"user": "ada", "status": "shipped", "cents": 900},
          4: {"user": "ada", "status": "delivered", "cents": 90000}}
done = set()
got = [refund(orders, "ada", i, done) for i in (1, 1, 2, 3, 4, 9)]
assert got == ["refunded", "already", "not found", "not allowed", "needs review", "not found"], got
assert done == {1}
