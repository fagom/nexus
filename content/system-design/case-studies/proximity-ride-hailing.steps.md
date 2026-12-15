## 1
A million active drivers reporting every four seconds is 250,000 updates a second. The data is short lived: only the latest position matters for matching. Keep current positions in memory, indexed by map cell, and search the rider's cell and its neighbours.

## 2
Cells of about a kilometre group nearby points under one key. A rider near a border is why neighbours are searched too. The index is kept in memory and rebuilt from fresh updates.

## 3
The same updates feed supply and demand maps, arrival estimates, fraud checks and support. Keeping them in a log separates those uses from the hot matching path. The matching path never waits for these consumers, so a slow analytics job cannot delay a ride.

## 4
The nearest driver by straight line may be across a river. Take a handful of candidates, compute travel time and choose, perhaps matching several riders together in a short batch.

## 5
Without a lock, two dispatchers offer one driver two rides. The trip moves through requested, offered, accepted, in progress and completed, each step stored so a restart loses nothing.

## 6
`UPDATE driver SET state='offered' WHERE id=? AND state='free'` succeeds once. If there is no answer in about fifteen seconds, set it back and try the next candidate. Without this, two riders can be promised the same driver.

## 7
Thousands request from one small area. Use smaller cells there, assign in batches and show an honest wait. A queue with a known delay is better than repeated failed matches.
