import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch(i):
    time.sleep(0.05)                       # I/O wait
    if i == 7:
        raise ValueError("bad record 7")
    return i * 10

start, total, failures = time.time(), 0, []
with ThreadPoolExecutor(max_workers=5) as pool:     # waits for all work on exit
    futures = {pool.submit(fetch, i): i for i in range(20)}
    for f in as_completed(futures):
        try:
            total += f.result()                     # exceptions surface here, not silently
        except ValueError as e:
            failures.append(str(e))
print("total", total, "failures", failures)
print(f"20 jobs of 50 ms on 5 workers: about {time.time() - start:.2f} s")
