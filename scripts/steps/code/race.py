import threading
import time

def run(lock):
    balance = 0
    def deposit():
        nonlocal balance
        for _ in range(200):
            if lock:
                lock.acquire()
            seen = balance          # read
            time.sleep(0)           # let another thread run, as the scheduler may at any time
            balance = seen + 1      # write
            if lock:
                lock.release()
    threads = [threading.Thread(target=deposit) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return balance

print("without lock:", run(None), "of 1600")
print("with lock:   ", run(threading.Lock()), "of 1600")
