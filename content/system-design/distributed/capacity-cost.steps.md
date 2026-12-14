## 1
A million daily users at 50 requests each is about 580 a second on average. The evening peak might be 3,000, and a campaign higher still. Campaigns, pay days and time of day matter, so plan for the highest hour you expect and revisit it.

## 2
If one instance holds 500 a second within target, 3,000 needs 6, and at 60% utilisation 10. Repeat the test after significant changes.

## 3
So 10 becomes 15, five per zone. Check the database, cache and network can carry the same failure. Without the extra, losing a zone overloads the other two and the small failure becomes a full outage.

## 4
A bill rising 20% while orders rise 40% is good news. Tagging resources by team and service makes the number attributable. It also exposes features that cost more to run than they earn.

## 5
Idle instances at night, forgotten test environments and data crossing zones are common waste. Commitments save money only on load that is truly steady.
