import queue
import threading

jobs = queue.Queue(maxsize=4)          # bounded: a slow consumer slows the producer down
results, lock = [], threading.Lock()
STOP = object()

def producer():
    for i in range(20):
        jobs.put(i)                    # blocks while the queue is full
    for _ in range(3):
        jobs.put(STOP)                 # one stop signal per consumer

def consumer():
    while (item := jobs.get()) is not STOP:
        with lock:
            results.append(item * item)

threads = [threading.Thread(target=producer)] + [threading.Thread(target=consumer) for _ in range(3)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(len(results), "results, sum", sum(results))
