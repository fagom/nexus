## 1
With 50 API threads and two minute transcodes, 50 uploads make the whole service unresponsive, even for requests that have nothing to do with video.

## 2
The response carries a job ID that the client can poll, or a notification follows. If 1,000 jobs arrive at once and 20 workers each take a minute, the last waits about 50 minutes, but nothing breaks.

## 3
The queue hides a delivered message for, say, 5 minutes. Longer jobs must extend that lease. Make the work repeatable: write output to a fixed name and record completion with a unique job ID.

## 4
After five failures the message moves aside with its error. Without this, a few poison messages can consume all workers. Someone must own the dead-letter queue and replay after the fix.

## 5
CPU can look normal while the backlog grows. At 2 jobs a second and 60 seconds each you need about 120 workers busy. Alert when the oldest message exceeds what users will wait.
