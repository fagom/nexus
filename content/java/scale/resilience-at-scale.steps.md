## 1
A service near capacity slows down, callers time out and retry, and the retries add load to a service that is already struggling. It can stay broken after the original trigger has gone, known as a metastable failure. Recovery then requires shedding load, not just waiting.

## 2
Google's SRE book describes adaptive client throttling: each client tracks requests sent and accepted, and starts rejecting locally when the ratio climbs. Amazon describes retry budgets using token buckets. In both, no central controller is needed, so the protection scales with the clients.

## 3
Label requests by importance. Under pressure, refuse analytics and prefetching first, then batch jobs, and keep checkout working. The server must reject cheaply, before parsing and database work, or refusing traffic costs almost as much as serving it.
