## 1
A request that takes 100 ms may use 2 ms of CPU and wait 98 ms on a database. A thread per request holds a megabyte of stack while doing nothing. An event loop lets one thread hold thousands of waiting connections, each costing kilobytes.

## 2
`await db.fetch()` starts the query and hands control back. The loop picks another task that is ready. Nothing interrupts a task between two awaits, unlike threads, so the switching points are visible in the code.

## 3
The loop asks the kernel, through `epoll` or `kqueue`, which of thousands of sockets have data, and resumes only those tasks. The cost follows the number of events, not the number of open connections.

## 4
`time.sleep(2)` or a two second image resize in one handler delays every other request by two seconds. The symptom is latency rising on unrelated endpoints. Python's debug mode warns about callbacks that run longer than 100 ms.

## 5
`await asyncio.to_thread(read_file, path)` moves a blocking call off the loop. For CPU-bound Python work threads do not help much because of the interpreter lock, so use a process pool and pass data by value.

## 6
`if balance >= 10: await save(); balance -= 10` can run twice, because another task passes the check while the first is waiting. Hold an `asyncio.Lock` across the check and update, or make the database do it atomically.

## 7
A task created and forgotten may fail silently or be garbage collected. `async with asyncio.TaskGroup() as tg:` waits for all of them; if one raises, the others are cancelled and the errors reach the caller.
