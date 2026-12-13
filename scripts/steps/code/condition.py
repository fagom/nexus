import threading

class Latch:
    """Wait until `count` events have happened."""
    def __init__(self, count):
        self.count = count
        self.cond = threading.Condition()

    def done(self):
        with self.cond:
            self.count -= 1
            if self.count == 0:
                self.cond.notify_all()

    def wait(self):
        with self.cond:
            while self.count > 0:       # always re-check: wake-ups can be spurious
                self.cond.wait()        # releases the lock while asleep

latch, log = Latch(3), []

def worker(i):
    log.append(f"worker {i} ready")
    latch.done()

def starter():
    latch.wait()
    log.append("all ready, starting")

threads = [threading.Thread(target=starter)] + [threading.Thread(target=worker, args=(i,)) for i in range(3)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(*log, sep="\n")
