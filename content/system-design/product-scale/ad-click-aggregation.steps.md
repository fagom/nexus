## 1
Say 10 billion clicks a day, about 100,000 a second. Because money depends on the counts, you need both fast approximate dashboards and exact billing numbers. Keep both paths simple enough that their numbers can be compared.

## 2
Clicks enter a log, and a stream job counts per ad per minute. Advertisers see spend within seconds, and a campaign can be paused when its budget runs out.

## 3
A retried click has the same ID and is dropped. Writing “ad 7, 12:05 = 4,312” rather than “add 12” means replaying a window gives the same result.

## 4
A click may overtake its impression by seconds. Buffer and retry rather than dropping, and after a limit send it aside, since a click with no impression may be fraud.

## 5
Count by when the click happened, not when it arrived. Wait a few minutes, close the window, and apply later events as adjustments. The watermark says how late you are willing to wait before reporting.

## 6
The batch job reads the raw log, removes fraud found later and produces the invoice figures. A large gap from the stream's numbers signals a bug. State which figure is final, so advertisers are not billed from estimates.

## 7
Append a random suffix, `ad7#0` to `ad7#9`, so ten partitions share the load, then sum the ten in a second step. Only hot campaigns need this; splitting every key would waste work. Detect hot keys from live traffic rather than listing them by hand.

## 8
Raw events are kept for weeks. After a logic fix, rerun the affected hours, and the keyed writes simply overwrite the wrong values. This is why the raw log matters more than any derived table.
