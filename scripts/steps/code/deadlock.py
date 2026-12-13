import threading

class Account:
    def __init__(self, id, balance):
        self.id, self.balance, self.lock = id, balance, threading.Lock()

def transfer(a, b, amount):
    first, second = sorted((a, b), key=lambda x: x.id)   # one global order: no cycle
    with first.lock, second.lock:
        a.balance -= amount
        b.balance += amount

x, y = Account(1, 1000), Account(2, 1000)
threads = [threading.Thread(target=lambda s=s, d=d: [transfer(s, d, 1) for _ in range(500)])
           for s, d in [(x, y), (y, x)] * 3]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("balances:", x.balance, y.balance, "total", x.balance + y.balance)

# Detecting the danger: try with a timeout instead of waiting for ever.
with x.lock:
    print("second attempt on a held lock:", x.lock.acquire(timeout=0.1))
