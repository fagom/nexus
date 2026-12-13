import threading

class AtomicInt:
    """CPython has no public compare-and-swap, so this simulates the hardware instruction."""
    def __init__(self):
        self.value = 0
        self._hw = threading.Lock()

    def compare_and_set(self, expected, new):
        with self._hw:
            if self.value != expected:
                return False
            self.value = new
            return True

counter, retries = AtomicInt(), []

def add():
    for _ in range(300):
        while True:                       # the lock-free pattern: read, compute, try, retry
            seen = counter.value
            if counter.compare_and_set(seen, seen + 1):
                break
            retries.append(1)

threads = [threading.Thread(target=add) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("count", counter.value, "of 2400; retried", len(retries), "times")
