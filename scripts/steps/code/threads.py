import threading
import time

def task(name, seconds, out):
    time.sleep(seconds)                      # stands in for waiting on the network or disk
    out.append(f"{name} on {threading.current_thread().name}")

start, out = time.time(), []
threads = [threading.Thread(target=task, args=(f"job{i}", 0.2, out)) for i in range(5)]
for t in threads:
    t.start()
for t in threads:
    t.join()                                 # wait for all of them
print(*sorted(out), sep="\n")
print(f"5 waits of 0.2 s took {time.time() - start:.1f} s: they overlapped")
