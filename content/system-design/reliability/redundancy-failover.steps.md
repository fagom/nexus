## 1
Identical stateless servers make any one disposable. Check that nothing else, such as a queue or cache, lives in only one zone.

## 2
At three zones each must run below about two thirds, or the survivors are overloaded and fail too.

## 3
Without a second copy the whole design has one point of failure. Test restoring from backups as well, since replication copies mistakes faithfully.

## 4
Too eager a failover promotes during a brief network blip; too slow a one extends the outage. Rehearse it, or it will surprise you.

## 5
A payments database may need RPO 0 and RTO of a minute; an analytics store can tolerate hours. Buy only what each needs.
