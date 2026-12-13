import threading

class Account:
    def __init__(self, balance):
        self.balance = balance
        self._lock = threading.RLock()      # reentrant: the same thread may take it again

    def withdraw(self, amount):
        with self._lock:                    # released even if an exception is raised
            if amount > self.balance:
                return False
            self.balance -= amount
            return True

    def withdraw_twice(self, amount):
        with self._lock:                    # a plain Lock would deadlock here
            return self.withdraw(amount), self.withdraw(amount)

account = Account(100)
threads = [threading.Thread(target=account.withdraw, args=(30,)) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("balance after ten withdrawals of 30:", account.balance)
print(Account(50).withdraw_twice(30))
