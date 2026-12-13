import threading
import time

permits = threading.Semaphore(3)          # at most three "connections" at once
barrier = threading.Barrier(5)            # five threads start the work together
lock, active, peak = threading.Lock(), 0, 0

def query():
    global active, peak
    barrier.wait()
    for _ in range(3):
        with permits:
            with lock:
                active += 1
                peak = max(peak, active)
            time.sleep(0.02)
            with lock:
                active -= 1

threads = [threading.Thread(target=query) for _ in range(5)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("peak concurrent queries:", peak)
